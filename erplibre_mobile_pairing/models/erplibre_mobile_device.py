# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging
import secrets
import uuid
from collections import Counter
from datetime import datetime, timedelta
from time import monotonic
from urllib.parse import urlparse

from odoo import _, api, fields, models, release
from odoo.exceptions import AccessError, UserError
from odoo.tools import str2bool
from odoo.tools.misc import hmac

from odoo.addons.base.models.res_users import KEY_CRYPT_CONTEXT

from ..const import (
    CODE_VALIDITY,
    DEFAULT_DEVICE_NAME,
    DEFAULTS,
    ICP_PREFIX,
    KEY_LIFETIME_BOUNDS,
    NTFY_DEADLINE_SECONDS,
    NTFY_MAX_DEVICES_PER_USER,
    NTFY_POSTCOMMIT_KEY,
    NTFY_TIMEOUT_SECONDS,
    POLL_INTERVALS,
    RECONFIRM_BOUNDS,
    TOPIC_PREFIX_RE,
)
from ..tools import (
    hash_secret,
    new_code,
    new_topic,
    ntfy_publish,
    ntfy_session,
    to_iso,
)

_logger = logging.getLogger(__name__)

# Key, in ``cr.cache``, of the set of API key ids that ``_drop_key`` is
# removing (rotation, revocation, expiry): the res.users.apikeys unlink
# override leaves their devices in their state instead of revoking them. The
# cursor cache, unlike the context, is out of reach of an RPC caller.
DROPPING_KEYS = "erplibre_mobile_pairing.dropping_keys"

# Hash of a random key, made once per process, that a key is checked against
# when no key row matches: a refusal costs the same hashing either way.
_DUMMY_KEY_HASH = []


def dummy_key_hash():
    """Return the hash a key is checked against when no key row matches."""
    if not _DUMMY_KEY_HASH:
        _DUMMY_KEY_HASH.append(KEY_CRYPT_CONTEXT.hash(secrets.token_hex(20)))
    return _DUMMY_KEY_HASH[0]


def is_valid_ntfy_url(url):
    """Tell whether ``url`` is empty (ntfy disabled) or an http(s) URL."""
    if not url:
        return True
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _parse_setting(key, raw):
    """Convert the stored string of setting ``key`` to its typed value.

    Return ``DEFAULTS[key]`` when ``raw`` is missing, does not parse, or
    falls outside the bounds the settings screen enforces.
    """
    default = DEFAULTS[key]
    if raw is False or raw is None:
        return default
    if isinstance(default, bool):
        return str2bool(raw, default)
    if key == "poll_interval_minutes":
        return int(raw) if raw in POLL_INTERVALS else default
    if key in ("key_lifetime_days", "reconfirm_days"):
        bounds = KEY_LIFETIME_BOUNDS if key == "key_lifetime_days" else RECONFIRM_BOUNDS
        try:
            value = int(raw)
        except ValueError:
            return default
        return value if bounds[0] <= value <= bounds[1] else default
    if key == "ntfy_topic_prefix":
        return raw if TOPIC_PREFIX_RE.match(raw) else default
    if key == "ntfy_url":
        return raw if is_valid_ntfy_url(raw) else default
    return raw


class ErplibreMobileDevice(models.Model):
    _name = "erplibre.mobile.device"
    _description = "ERPLibre mobile device"
    _order = "paired_at desc, id desc"

    name = fields.Char(required=True)
    name_from_odoo = fields.Boolean(
        help="The name was typed in Odoo when the pairing code was issued."
    )
    user_id = fields.Many2one(
        "res.users", required=True, index=True, ondelete="cascade"
    )
    state = fields.Selection(
        [("pending", "Pending"), ("active", "Active"), ("revoked", "Revoked")],
        required=True,
        default="pending",
        index=True,
    )
    device_uuid = fields.Char(
        string="Device UUID",
        required=True,
        default=lambda self: str(uuid.uuid4()),
        copy=False,
    )
    paired_at = fields.Datetime()
    confirmed_at = fields.Datetime(
        help="Last time the user proved their identity for this device."
    )
    key_expiry = fields.Datetime()
    last_activity = fields.Datetime()
    revoked_at = fields.Datetime()
    phone_model = fields.Char()
    app_version = fields.Char()
    ntfy_topic = fields.Char(string="ntfy Topic")
    # res.users.apikeys is a table Odoo creates itself (_auto=False), so the
    # ORM puts no foreign key on this column: a deleted key leaves a dangling
    # id, and every reader goes through .exists().
    apikey_id = fields.Many2one("res.users.apikeys", string="API Key", readonly=True)
    code_hash = fields.Char(index=True, groups=fields.NO_ACCESS)
    code_deadline = fields.Datetime()
    hardware_hash = fields.Char(index=True, groups=fields.NO_ACCESS)
    # Keyed digest of the user's email address when the device was paired:
    # the revoke dialog sends no password reset mail to an address changed
    # since.
    email_hash = fields.Char(groups=fields.NO_ACCESS)
    hardware_blocked = fields.Boolean(
        readonly=True,
        help="Revoked by an administrator: while the setting blocks revoked "
        "hardware, this phone cannot pair again.",
    )
    reconfirm_deadline = fields.Datetime(compute="_compute_reconfirm_deadline")

    _sql_constraints = [
        (
            "device_uuid_unique",
            "unique(device_uuid)",
            "A device with this UUID already exists.",
        ),
    ]

    @api.depends("confirmed_at")
    def _compute_reconfirm_deadline(self):
        period = timedelta(days=self._get_pairing_settings()["reconfirm_days"])
        for device in self:
            device.reconfirm_deadline = (
                device.confirmed_at + period if device.confirmed_at else False
            )

    @api.model
    def _get_pairing_settings(self):
        """Return the module settings as typed values, keyed as ``DEFAULTS``."""
        get_param = self.env["ir.config_parameter"].sudo().get_param
        return {
            key: _parse_setting(key, get_param(ICP_PREFIX + key)) for key in DEFAULTS
        }

    @api.model
    def _create_pending(self, user, name=False):
        """Create a pending device of ``user`` with a one-time pairing code.

        Return ``(device, code)``. Only the code's hash is stored; the clear
        code exists in the returned value alone.
        """
        code = new_code()
        device = self.create(
            {
                "name": name or DEFAULT_DEVICE_NAME,
                "name_from_odoo": bool(name),
                "user_id": user.id,
                "state": "pending",
                "code_hash": hash_secret(code),
                "code_deadline": fields.Datetime.now() + CODE_VALIDITY,
            }
        )
        return device, code

    @api.model
    def _consume_code(self, code):
        """Spend the one-time ``code`` and return its pending device.

        Return an empty recordset when no pending device has this unexpired
        code. A single UPDATE clears the hash and returns the row, so two
        concurrent claims of one code cannot both receive the device.
        """
        self.flush_model()
        self.env.cr.execute(
            """
            UPDATE erplibre_mobile_device SET code_hash = NULL
            WHERE code_hash = %s AND state = 'pending' AND code_deadline >= %s
            RETURNING id
            """,
            [hash_secret(code), fields.Datetime.now()],
        )
        ids = [row[0] for row in self.env.cr.fetchall()]
        self.invalidate_model()
        return self.browse(ids)

    @api.model
    def _pair(self, user, values, pending=None):
        """Activate a device of ``user``, give it a key; return ``(device, key)``.

        ``values`` holds the validated request fields ``device_name``,
        ``phone_model``, ``app_version``, ``hardware_id`` and ``device_uuid``
        (each absent or None when not sent). An active device of ``user``
        with ``device_uuid`` is re-paired and ``pending`` is deleted; else
        ``pending`` is activated; else a new device is created. The name
        typed in Odoo on ``pending`` wins over ``device_name``, then
        ``phone_model``, then the default name.
        """
        devices = self.sudo()
        pending = pending.sudo() if pending else devices.browse()
        device = devices.browse()
        if values.get("device_uuid"):
            device = devices.search(
                [
                    ("user_id", "=", user.id),
                    ("state", "=", "active"),
                    ("device_uuid", "=", values["device_uuid"]),
                ],
                limit=1,
            )
        odoo_name = pending.name if pending.name_from_odoo else False
        if device:
            pending.unlink()
        elif pending:
            device = pending
        else:
            device = devices.create({"name": DEFAULT_DEVICE_NAME, "user_id": user.id})
        now = fields.Datetime.now()
        vals = {
            "name": odoo_name
            or values.get("device_name")
            or values.get("phone_model")
            or DEFAULT_DEVICE_NAME,
            "name_from_odoo": bool(odoo_name),
            "state": "active",
            "paired_at": now,
            "confirmed_at": now,
            "last_activity": now,
            "code_hash": False,
            "code_deadline": False,
            "email_hash": device._owner_email_hash(),
        }
        # A re-paired device keeps its stored phone details the app omits.
        for fname in ("phone_model", "app_version"):
            if values.get(fname):
                vals[fname] = values[fname]
        if values.get("hardware_id"):
            vals["hardware_hash"] = hash_secret(values["hardware_id"])
        if not device.ntfy_topic:
            prefix = self._get_pairing_settings()["ntfy_topic_prefix"]
            vals["ntfy_topic"] = new_topic(prefix)
        device.write(vals)
        key = device._issue_key()
        return device.with_env(self.env), key

    def _owner_email_hash(self):
        """Return the keyed digest of the email address of the device's user.

        The address is compared trimmed and lowercased; no address has a
        digest too, so a user without one stays comparable.
        """
        self.ensure_one()
        email = (self.sudo().user_id.email or "").strip().lower()
        return hmac(self.env(su=True), "erplibre_mobile_pairing-email", email)

    def _credentials_payload(self, key):
        """Return the ``credentials`` object of a pairing or renew reply."""
        self.ensure_one()
        device = self.sudo()
        return {
            "uid": device.user_id.id,
            "key": key,
            "key_expiry": to_iso(device.key_expiry),
            "reconfirm_deadline": to_iso(device.reconfirm_deadline),
        }

    @api.model
    def _sync_defaults_payload(self, settings=None):
        """Return the sync defaults a phone that follows Odoo applies.

        ``{"auto_sync": bool, "poll_interval_minutes": int}``, read from
        ``settings`` (a ``_get_pairing_settings`` result) or from the stored
        settings when None. The interval is one of ``POLL_INTERVALS``.
        """
        if settings is None:
            settings = self._get_pairing_settings()
        return {
            "auto_sync": settings["auto_sync"],
            "poll_interval_minutes": settings["poll_interval_minutes"],
        }

    def _pairing_payload(self, key):
        """Return the pairing reply of the device holding ``key``, minus ``ok``.

        ``application`` is the record the app builds; sync and ntfy values
        are the module defaults at this moment.
        """
        self.ensure_one()
        device = self.sudo()
        settings = self._get_pairing_settings()
        sync = self._sync_defaults_payload(settings)
        return {
            "application": {
                "url": device.get_base_url(),
                "database": self.env.cr.dbname,
                "username": device.user_id.login,
                "odoo_version": release.major_version,
                "device_uuid": device.device_uuid,
                "device_name": device.name,
                "auto_sync": sync["auto_sync"],
                "poll_interval_minutes": sync["poll_interval_minutes"],
                "ntfy_url": settings["ntfy_url"],
                "ntfy_topic": device.ntfy_topic,
                # The read-only token: the publish one stays on the server.
                "ntfy_token": settings["ntfy_subscribe_token"],
            },
            "credentials": device._credentials_payload(key),
        }

    def _issue_key(self):
        """Give the device a new global API key and return it in clear.

        The previous key is removed first. The key belongs to the device's
        user and expires after the configured key lifetime, or sooner when
        the longest API key duration among the user's groups is shorter, as
        for a key the user creates; an administrator's key is not bounded by
        the groups, as in Odoo. Groups whose durations are all 0 bound the
        key to 1 day, as Odoo bounds a key the user creates.
        """
        self.ensure_one()
        device = self.sudo()
        device._drop_key()
        lifetime = self._get_pairing_settings()["key_lifetime_days"]
        owner = device.user_id
        if not owner._is_system():
            group_days = max(owner.groups_id.mapped("api_key_duration"), default=0)
            lifetime = min(lifetime, group_days or 1.0)
        expiry = fields.Datetime.now() + timedelta(days=lifetime)
        # _generate writes the key for env.user, and checks the duration
        # against that user's groups unless in sudo: the key is generated as
        # the device's user, in sudo, whoever calls this method.
        key = (
            self.env["res.users.apikeys"]
            .with_user(device.user_id)
            .sudo()
            ._generate(None, f"ERPLibre mobile: {device.name}", expiry)
        )
        # _generate returns only the key: its row is found back by the user
        # and the key's index, the newest row winning.
        self.env.cr.execute(
            """
            SELECT id FROM res_users_apikeys
            WHERE user_id = %s AND index = %s
            ORDER BY id DESC LIMIT 1
            """,
            [device.user_id.id, key[:8]],
        )
        device.write({"apikey_id": self.env.cr.fetchone()[0], "key_expiry": expiry})
        return key

    def _check_key(self, key):
        """Tell whether ``key`` is the current, unexpired key of this device.

        Only the device's own key row is compared, so a valid key of another
        device of the same user is refused. A device without a current key
        row checks ``key`` against a dummy hash: the answer time does not
        tell it from a device whose key is wrong.
        """
        self.ensure_one()
        device = self.sudo()
        row = None
        if device.apikey_id and key:
            self.env.cr.execute(
                """
                SELECT key FROM res_users_apikeys
                WHERE id = %s AND user_id = %s
                  AND (expiration_date IS NULL OR expiration_date >= %s)
                """,
                [device.apikey_id.id, device.user_id.id, fields.Datetime.now()],
            )
            row = self.env.cr.fetchone()
        if not row:
            KEY_CRYPT_CONTEXT.verify(key or "", dummy_key_hash())
            return False
        return KEY_CRYPT_CONTEXT.verify(key, row[0])

    def _drop_key(self):
        """Remove the API key of each device; the device state is unchanged.

        The unlink override of ``res.users.apikeys`` clears the registry
        cache, in which ``res.users.check`` keeps each accepted key per
        worker; a device without a key clears nothing. A referenced key row
        that no longer exists was deleted in SQL by Odoo's own cleanup of
        expired keys, which clears no cache: the cache is cleared here.
        """
        devices = self.sudo().filtered("apikey_id")
        if not devices:
            return
        refs = devices.apikey_id
        keys = refs.exists()
        if keys:
            dropping = self.env.cr.cache.setdefault(DROPPING_KEYS, set())
            dropping.update(keys.ids)
            try:
                keys.sudo()._remove()
            finally:
                dropping.difference_update(keys.ids)
        if len(keys) < len(refs):
            self.env.registry.clear_cache()
        devices.write({"apikey_id": False})

    def unlink(self):
        # The key is a row of Odoo's own table: without this, it outlives
        # its deleted device and authenticates until its expiry, out of
        # reach of the expiry cron and of any revocation.
        self._drop_key()
        return super().unlink()

    def _touch(self, phone_model=None, app_version=None):
        """Set the last activity of the devices to now, in sudo.

        ``phone_model`` and ``app_version`` are stored when given; None
        keeps the stored value.
        """
        vals = {"last_activity": fields.Datetime.now()}
        if phone_model:
            vals["phone_model"] = phone_model
        if app_version:
            vals["app_version"] = app_version
        self.sudo().write(vals)

    @api.model
    def mobile_ping(self, device_uuid, app_version=None):
        """Record the activity of the caller's device ``device_uuid``.

        The app calls it over ``/jsonrpc`` with the device's key, once per
        sync. An active device of the calling user answers its state, key
        expiry, re-confirmation deadline and, under ``sync``, the sync
        defaults of ``_sync_defaults_payload``; it stores ``app_version``
        (a string of at most 32 characters, ignored otherwise). Any other
        ``device_uuid`` answers ``{"state": "unknown"}`` and writes nothing,
        so a caller learns nothing about the devices of other users.
        """
        if not isinstance(device_uuid, str):
            return {"state": "unknown"}
        device = self.sudo().search(
            [
                ("device_uuid", "=", device_uuid),
                ("state", "=", "active"),
                ("user_id", "=", self.env.uid),
            ],
            limit=1,
        )
        if not device:
            return {"state": "unknown"}
        version = app_version.strip() if isinstance(app_version, str) else ""
        device._touch(app_version=version if len(version) <= 32 else None)
        return {
            "state": "active",
            "key_expiry": to_iso(device.key_expiry),
            "reconfirm_deadline": to_iso(device.reconfirm_deadline),
            "sync": self._sync_defaults_payload(),
        }

    def _revoke(self, block_hardware=False):
        """Revoke the devices: no key, no pending code, state ``revoked``.

        ``block_hardware`` marks their phones as blocked, refused by the
        pairing routes while the ``block_revoked_hardware`` setting is on. A
        revocation without it leaves a block in place: only an administrator
        sets one, and nothing else clears it.
        """
        vals = {
            "state": "revoked",
            "revoked_at": fields.Datetime.now(),
            "code_hash": False,
        }
        if block_hardware:
            vals["hardware_blocked"] = True
        self.sudo().write(vals)
        self._drop_key()

    def _check_can_revoke(self):
        """Raise ``AccessError`` unless the current user owns the device.

        An administrator may revoke any device. The owner and the state are
        read in sudo so the answer does not depend on the record rules of the
        caller. A device already revoked raises ``UserError``: revoking it
        again would rewrite what its revocation recorded.
        """
        self.ensure_one()
        device = self.sudo()
        if device.user_id != self.env.user and not self.env.user._is_system():
            raise AccessError(_("You can only revoke your own mobile devices."))
        if device.state == "revoked":
            raise UserError(_("This mobile device is already revoked."))

    def action_open_revoke_wizard(self):
        """Return the action of the revoke dialog for this device."""
        self._check_can_revoke()
        return {
            "type": "ir.actions.act_window",
            "res_model": "erplibre.mobile.device.revoke.wizard",
            "name": _("Revoke a mobile device"),
            "target": "new",
            "views": [(False, "form")],
            "context": {"default_device_id": self.id},
        }

    @api.autovacuum
    def _gc_pending_devices(self):
        """Delete pending devices whose pairing code expired over a day ago."""
        self.sudo().search(
            [
                ("state", "=", "pending"),
                ("code_deadline", "<", fields.Datetime.now() - timedelta(days=1)),
            ]
        ).unlink()

    @api.model
    def _cron_expire_keys(self):
        """Remove the keys of active devices whose key lifetime is over.

        Also revoke the active devices whose user is no longer an active
        internal user: a change of groups written from the group's side, or
        through an implied group, does not pass through the users' ``write``.
        """
        devices = self.sudo()
        devices.search(
            [
                ("state", "=", "active"),
                ("apikey_id", "!=", False),
                ("key_expiry", "<=", fields.Datetime.now()),
            ]
        )._drop_key()
        owners = devices.search([("state", "=", "active")]).user_id
        owners._erplibre_mobile_revoke_lost_devices()

    @api.model
    def _ntfy_signal_users(self, users):
        """Wake the phones of ``users`` once the transaction has committed.

        The topics of the ``NTFY_MAX_DEVICES_PER_USER`` most recently active
        devices of each user join a set kept in ``cr.postcommit.data``; the
        first call of a transaction registers the one callback that posts
        each topic of the set once, with the publish token. Nothing happens
        without a configured ntfy URL, and a rolled-back transaction clears
        ``postcommit``, so it publishes nothing.
        """
        settings = self._get_pairing_settings()
        if not settings["ntfy_url"] or not users:
            return
        devices = (
            self.sudo()
            .search(
                [
                    ("user_id", "in", users.ids),
                    ("state", "=", "active"),
                    ("ntfy_topic", "!=", False),
                ]
            )
            .sorted(
                lambda device: (device.last_activity or datetime.min, device.id),
                reverse=True,
            )
        )
        per_user = Counter()
        topics = set()
        for device in devices:
            if per_user[device.user_id.id] < NTFY_MAX_DEVICES_PER_USER:
                per_user[device.user_id.id] += 1
                topics.add(device.ntfy_topic)
        postcommit = self.env.cr.postcommit
        entry = postcommit.data.get(NTFY_POSTCOMMIT_KEY)
        if entry is None:
            entry = postcommit.data[NTFY_POSTCOMMIT_KEY] = {
                "url": settings["ntfy_url"],
                "token": settings["ntfy_publish_token"],
                "topics": set(),
            }
            postcommit.add(lambda: self._ntfy_publish_all(entry))
        entry["topics"] |= topics

    @api.model
    def _ntfy_publish_all(self, entry):
        """Post each topic of ``entry``; runs after the commit, on no cursor.

        It runs inside the request that wrote, once the write is saved, so
        its exceptions are caught (an error here would reach the user although
        the data is committed). One HTTP session carries every post, each
        post has a short timeout, and the posts stop at
        ``NTFY_DEADLINE_SECONDS``: the topics left are skipped, and counted in
        one warning, so a slow ntfy server never holds the worker much longer.
        A failure is logged by exception class, and HTTP status when the
        server answered, only: the topic, token and URL are secrets.
        """
        deadline = monotonic() + NTFY_DEADLINE_SECONDS
        skipped = 0
        session = ntfy_session()
        try:
            for topic in sorted(entry["topics"]):
                left = deadline - monotonic()
                if left <= 0:
                    skipped += 1
                    continue
                try:
                    ntfy_publish(
                        session,
                        entry["url"],
                        topic,
                        entry["token"],
                        timeout=min(NTFY_TIMEOUT_SECONDS, left),
                    )
                except Exception as error:
                    response = getattr(error, "response", None)
                    _logger.warning(
                        "ntfy signal failed: %s%s",
                        type(error).__name__,
                        f" {response.status_code}" if response is not None else "",
                    )
        finally:
            session.close()
        if skipped:
            _logger.warning(
                "ntfy signal: %s topic(s) skipped past the deadline", skipped
            )

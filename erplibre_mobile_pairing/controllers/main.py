# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging
import re

from odoo import SUPERUSER_ID, http, release
from odoo.exceptions import AccessDenied
from odoo.http import request

from ..const import API_VERSION
from ..exceptions import ERRORS, MESSAGES, PairingError
from ..tools import rate_ip, rate_subject

_logger = logging.getLogger(__name__)

MODULE = "erplibre_mobile_pairing"

# Request field -> (pattern the whole value must match or None, max length).
# Every value is a non-empty string; the length bound applies after trimming.
# "totp_code" carries any 6-digit 2FA code: the authenticator app's, or the
# one the email 2FA bridge sends, which Odoo derives with the same TOTP.
FIELD_RULES = {
    "db": (None, 128),
    "code": (re.compile(r"[A-Za-z0-9_-]{32}"), 32),
    "login": (None, 256),
    "password": (None, 4096),
    "totp_code": (re.compile(r"[0-9]{6}"), 6),
    "key": (re.compile(r"[0-9a-f]{40}"), 40),
    "device_uuid": (
        re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"),
        36,
    ),
    "device_name": (None, 64),
    "phone_model": (None, 128),
    "app_version": (None, 32),
    "hardware_id": (None, 128),
}
# Fields validated as sent: surrounding spaces belong to the value.
UNTRIMMED_FIELDS = ("password",)
# Optional fields describing the phone, accepted by claim and login.
DEVICE_FIELDS = (
    "device_name",
    "phone_model",
    "app_version",
    "hardware_id",
    "device_uuid",
)


class ErplibreMobilePairingController(http.Controller):
    """Routes the mobile app calls, without a session, to pair a phone.

    Each route answers JSON with its HTTP status and ``Cache-Control:
    no-store``, and turns a ``PairingError`` into the contract's error body.
    Any other exception is left to Odoo, which answers a non-JSON error page.
    """

    def _json_body(self):
        """Return the request body parsed as a JSON object.

        The body must be sent as ``application/json``, a type a browser
        cannot send cross-site without a preflight: a page of another site
        cannot spend the rate limit of its visitors' addresses.
        """
        if request.httprequest.mimetype != "application/json":
            raise PairingError("bad_request", field="content_type")
        try:
            body = request.get_json_data()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            raise PairingError("bad_request", field="body")
        return body

    def _field(self, body, name, required=False):
        """Return the field ``name`` of ``body``, validated by ``FIELD_RULES``.

        Strings are trimmed first, except ``UNTRIMMED_FIELDS``. A value that
        is missing, ``null`` or ``""`` returns None, or raises ``bad_request``
        when ``required``; a value of another type or outside its rule raises
        ``bad_request`` naming the field.
        """
        value = body.get(name)
        if isinstance(value, str) and name not in UNTRIMMED_FIELDS:
            value = value.strip()
        if value is None or value == "":
            if required:
                raise PairingError("bad_request", field=name)
            return None
        pattern, max_length = FIELD_RULES[name]
        if (
            not isinstance(value, str)
            or len(value) > max_length
            or (pattern and not pattern.fullmatch(value))
        ):
            raise PairingError("bad_request", field=name)
        return value

    def _device_values(self, body):
        """Return the validated ``DEVICE_FIELDS`` of ``body``, None when absent."""
        return {name: self._field(body, name) for name in DEVICE_FIELDS}

    def _check_db(self, db):
        """Raise ``database_mismatch`` unless the request reached ``db``.

        The body does not name the database reached: a client learns it only
        by naming it.
        """
        if db != request.db:
            raise PairingError("database_mismatch")

    def _client_ip(self):
        """Return the client address as the rate limit counts it (``rate_ip``).

        Behind a proxy, the address is the client's only when Odoo runs with
        ``proxy_mode`` and its own port is not reachable from outside.
        """
        return rate_ip(request.httprequest.remote_addr)

    def _rate(self, ip, subject):
        """Raise ``rate_limited`` while ``ip`` or ``subject`` is over its limit.

        A rate-limit key held by a concurrent request is waited for a moment,
        then refused with a short wait (``_retry_after``); the keys taken
        stay locked until the end of the transaction.
        """
        wait = request.env["erplibre.mobile.pairing.attempt"]._retry_after(ip, subject)
        if wait:
            raise PairingError("rate_limited", retry_after=wait)

    def _user_subject(self, user):
        """Return the rate-limit subject of ``user``'s 2FA codes."""
        return rate_subject(request.env, "user", user.id)

    def _check_mfa(self, user, totp_code, route):
        """Check the 2FA of ``user`` under the rate limit of the user.

        A wrong code counts against the user as well as against the route's
        own subject, so the login route and every paired device of a user
        share one budget of 2FA guesses. While it is spent, ``rate_limited``
        is raised before any code is examined. A code is accepted once: the
        user's subject stays locked until the transaction ends, so a second
        request with the same code is refused, by the lock while the first
        runs, then by the spent code (``erplibre.mobile.pairing.otp``).
        """
        subject = self._user_subject(user)
        self._rate(False, subject)
        try:
            user._erplibre_mobile_check_mfa(totp_code)
        except PairingError as err:
            if err.code == "totp_invalid":
                request.env["erplibre.mobile.pairing.attempt"]._record_failure(
                    False, subject, route
                )
            raise

    def _reply(self, data, status=200):
        """Return ``data`` as a JSON response that no cache may keep."""
        return request.make_json_response(
            data, headers=[("Cache-Control", "no-store")], status=status
        )

    def _error(self, err, ip, subject, route):
        """Return the error response of ``err``.

        A failure the contract counts is recorded first, against ``ip`` and
        the hashed ``subject``; ``rate_limited`` also sets ``Retry-After``.
        """
        status, counted = ERRORS[err.code]
        if counted:
            request.env["erplibre.mobile.pairing.attempt"]._record_failure(
                ip, subject, route
            )
        _logger.info("Pairing %s refused: %s", route, err.code)
        body = {"ok": False, "error": err.code, "message": MESSAGES[err.code]}
        body.update(err.extra)
        response = self._reply(body, status=status)
        if err.code == "rate_limited":
            response.headers["Retry-After"] = str(err.extra["retry_after"])
        return response

    @http.route(
        "/erplibre_mobile/pair/info",
        type="http",
        auth="none",
        methods=["GET"],
        csrf=False,
        readonly=True,
    )
    def pair_info(self, db=None, **kwargs):
        """Announce the module, its API version and the pairing settings.

        The optional query parameter ``db`` is compared with the database
        the request reached; ``database`` is answered only when it matches.
        """
        # An auth='none' request has no user: the superuser reads settings.
        request.update_env(user=SUPERUSER_ID)
        db = db.strip() if isinstance(db, str) else ""
        try:
            if db:
                self._check_db(db)
        except PairingError as err:
            return self._error(err, self._client_ip(), False, "info")
        settings = request.env["erplibre.mobile.device"]._get_pairing_settings()
        body = {
            "ok": True,
            "module": MODULE,
            "api_version": API_VERSION,
            "odoo_version": release.major_version,
            "features": request.env["res.users"]._erplibre_mobile_pairing_features(),
            "key_lifetime_days": settings["key_lifetime_days"],
            "reconfirm_days": settings["reconfirm_days"],
        }
        if db:
            body["database"] = request.db
        return self._reply(body)

    @http.route(
        "/erplibre_mobile/pair/claim",
        type="http",
        auth="none",
        methods=["POST"],
        csrf=False,
        # auth='none' routes default to a read-only cursor; claim writes.
        readonly=False,
    )
    def pair_claim(self, **kwargs):
        """Trade a one-time pairing code for a device key and its record.

        The rate limit runs before the code is looked up. The code is spent
        by the first claim that reaches it, even when that claim then fails.
        """
        # An auth='none' request has no user: the superuser gives the device
        # rows a real author; the key itself belongs to the code's user.
        request.update_env(user=SUPERUSER_ID)
        ip = self._client_ip()
        Device = request.env["erplibre.mobile.device"]
        try:
            body = self._json_body()
            db = self._field(body, "db", required=True)
            code = self._field(body, "code", required=True)
            values = self._device_values(body)
            self._check_db(db)
            self._rate(ip, False)
            pending = Device._consume_code(code)
            if not pending:
                raise PairingError("code_invalid")
            user = pending.user_id
            if not (user._is_internal() and user.active):
                _logger.info("Pairing claim refused for user %s", user.id)
                raise PairingError("user_not_allowed")
            device, key = Device._pair(user, values, pending=pending)
        except PairingError as err:
            return self._error(err, ip, False, "claim")
        _logger.info("Pairing claim: device %s paired for user %s", device.id, user.id)
        return self._reply({"ok": True, **device._pairing_payload(key)})

    @http.route(
        "/erplibre_mobile/pair/login",
        type="http",
        auth="none",
        methods=["POST"],
        csrf=False,
        # auth='none' routes default to a read-only cursor; login writes.
        readonly=False,
    )
    def pair_login(self, **kwargs):
        """Trade a login, its password and, with 2FA, its code for a device key.

        The checks run in the contract's order, and no device is touched
        before the last one passes. The rate-limit subject is the keyed
        digest of the lowercased login, so a password typed as a login is
        never stored; failures count per (login, client address), so the
        failures sent from other addresses never refuse the user's own. A
        wrong 2FA code also counts against the user.
        """
        # An auth='none' request has no user: the superuser gives the device
        # rows a real author; the key itself belongs to the authenticated user.
        request.update_env(user=SUPERUSER_ID)
        ip = self._client_ip()
        subject = False
        try:
            body = self._json_body()
            db = self._field(body, "db", required=True)
            login = self._field(body, "login", required=True)
            password = self._field(body, "password", required=True)
            totp_code = self._field(body, "totp_code")
            values = self._device_values(body)
            self._check_db(db)
            subject = rate_subject(request.env, "login", login.lower())
            self._rate(ip, subject)
            try:
                user = request.env["res.users"]._erplibre_mobile_check_password(
                    login, password
                )
            except AccessDenied as err:
                raise PairingError("credentials_invalid") from err
            if not user._is_internal():
                raise PairingError("user_not_allowed")
            self._check_mfa(user, totp_code, "login")
            device, key = request.env["erplibre.mobile.device"]._pair(user, values)
        except PairingError as err:
            return self._error(err, ip, subject, "login")
        _logger.info("Pairing login: device %s paired for user %s", device.id, user.id)
        return self._reply({"ok": True, **device._pairing_payload(key)})

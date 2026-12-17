# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import functools
import re
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.osv import expression
from odoo.tools import str2bool

EVENTS = [("send", "Sent"), ("receive", "Received"), ("delete", "Deleted")]
LOG_LIMIT = 20
BATCH_LIMIT = 500
APP_VERSION_MAX = 32
CLIENT_UUID_RE = re.compile(r"^[0-9A-Za-z-]{1,64}$")
# System parameters of the settings in ``res_config_settings.py``.
DETAIL_PARAM = "erplibre_mobile_sync.trace_detail"
# Off unless an administrator turns it on: an upgrade deletes nothing.
PURGE_PARAM = "erplibre_mobile_sync.trace_purge"
RETENTION_PARAM = "erplibre_mobile_sync.trace_retention_days"
RETENTION_DEFAULT = 90
# Inclusive bounds, in days, of the exchange retention.
RETENTION_BOUNDS = (1, 3650)
# The fields a changes summary may name, as the app's wire names, in the
# order an exchange stores and shows them.
TRACE_FIELDS = ("title", "tags", "date", "done", "archived", "pinned")
# The paragraph counts of a changes summary, each an int within
# 0..CHANGES_COUNT_MAX.
CHANGES_COUNTS = ("added", "changed", "moved", "removed")
CHANGES_COUNT_MAX = 10000


class ErplibreMobileSyncLink(models.Model):
    """One note of the app linked to one Odoo record, for one user.

    A row only traces the synchronisation: who exchanges the record, from
    which paired phone and app version, when first and last, plus the
    ``LOG_LIMIT`` newest exchanges. The sync itself never reads it. Rows are
    written in sudo by ``mobile_trace`` only; users read their own rows,
    administrators read and delete every row.

    The row of another user also passes ``_visible_domain``: a user who is
    not an administrator sees it only when they can read the record it
    names, whatever the record rules of this model grant.
    """

    _name = "erplibre.mobile.sync.link"
    _description = "ERPLibre mobile sync link"
    _order = "last_sync desc, id desc"
    _rec_name = "client_uuid"

    res_model = fields.Char("Model", required=True, index=True, readonly=True)
    res_id = fields.Many2oneReference(
        "Record ID",
        model_field="res_model",
        required=True,
        index=True,
        readonly=True,
    )
    client_uuid = fields.Char("Note ID", required=True, index=True, readonly=True)
    user_id = fields.Many2one(
        "res.users",
        "User",
        required=True,
        index=True,
        ondelete="cascade",
        readonly=True,
    )
    device_id = fields.Many2one(
        "erplibre.mobile.device",
        "Phone",
        index="btree_not_null",
        ondelete="set null",
        readonly=True,
    )
    app_version = fields.Char("App version", readonly=True)
    first_sync = fields.Datetime("First sync", readonly=True)
    last_sync = fields.Datetime("Last sync", readonly=True)
    last_event = fields.Selection(EVENTS, "Last exchange", readonly=True)
    event_ids = fields.One2many(
        "erplibre.mobile.sync.link.event", "link_id", "Exchanges", readonly=True
    )
    # Computed in the reader's env, never in sudo: empty when the record is
    # deleted or the reader cannot read it.
    record_ref = fields.Reference(
        selection="_selection_record_models",
        string="Record",
        compute="_compute_record_ref",
    )

    _sql_constraints = [
        (
            "link_unique",
            "unique(res_model, res_id, client_uuid, user_id)",
            "This note is already linked to this record for this user.",
        )
    ]

    @api.model
    def _selection_record_models(self):
        """Return every model as ``(model, name)``, the choices of ``record_ref``."""
        return [(m.model, m.name) for m in self.env["ir.model"].sudo().search([])]

    @api.depends("res_model", "res_id")
    @api.depends_context("uid", "allowed_company_ids")
    def _compute_record_ref(self):
        """Name the record of each row, for a reader of that record only.

        The rows are grouped by model; a model missing from the registry or
        abstract names nothing. A row gets ``"model,id"`` when its record
        exists and passes ``_filtered_access("read")`` (model access and
        record rules of the current user), ``False`` otherwise. The user and
        the allowed companies key the cache: without them, the value computed
        for a first reader, an administrator say, would be served to every
        reader of the transaction.
        """
        self.record_ref = False
        for model, links in self.grouped("res_model").items():
            if model not in self.env or self.env[model]._abstract:
                continue
            records = self.env[model].browse(links.mapped("res_id"))
            readable = set(records.exists()._filtered_access("read").ids)
            for link in links:
                if link.res_id in readable:
                    link.record_ref = f"{model},{link.res_id}"

    def action_open_record(self):
        """Return the form action of the row's record.

        Raise ``AccessError`` when ``record_ref`` is empty: the record is
        deleted or the current user cannot read it.
        """
        self.ensure_one()
        record = self.record_ref
        if not record:
            raise AccessError(
                self.env._("You cannot read the record of this exchange.")
            )
        return {
            "type": "ir.actions.act_window",
            "res_model": record._name,
            "res_id": record.id,
            "views": [(False, "form")],
            "target": "current",
        }

    @api.model
    def _shared_record_models(self):
        """Return the models whose rows a user may read beyond their own.

        Empty here: a bridge that grants a group the rows of its model, by a
        record rule, adds that model. Rows of any other model stay limited to
        their own user, whatever a rule grants.
        """
        return []

    @api.model
    def _visible_domain(self):
        """Return the domain of the rows the current user may see.

        Their own rows, plus the rows of a model of ``_shared_record_models``
        whose record the current user reads: the right side is the query of
        that model's ``_search``, which applies its record rules (company,
        private tasks...) as a SQL subquery. Archived records count, the
        rules deciding alone. A model the user has no read access to adds
        nothing, its ``_search`` raising instead.
        """
        domain = [("user_id", "=", self.env.uid)]
        for model in self._shared_record_models():
            records = self.env[model].with_context(active_test=False)
            if not records.has_access("read"):
                continue
            readable = records._search([])
            domain = expression.OR(
                [domain, [("res_model", "=", model), ("res_id", "in", readable)]]
            )
        return domain

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None):
        """Restrict every search of a non-administrator to ``_visible_domain``.

        Covers ``search``, ``search_read``, ``read_group``, a One2many read
        and the fetch of named ids, which all build their query here.
        """
        if not self.env.is_system():
            domain = expression.AND([domain, self._visible_domain()])
        return super()._search(domain, offset=offset, limit=limit, order=order)

    def _check_access(self, operation):
        """Refuse, beyond the record rules, the rows ``_search`` hides.

        ``check_access`` and ``has_access`` on named rows test the rules in
        sudo, without ``_search``: the rows of ``self`` that a search by id
        does not return are forbidden here.
        """
        result = super()._check_access(operation)
        if result or not any(self._ids) or self.env.is_system():
            return result
        forbidden = self - self.search([("id", "in", self.ids)])
        if forbidden:
            return forbidden, functools.partial(
                self.env["ir.rule"]._make_access_error, operation, forbidden
            )
        return None

    @api.model
    def _trace_detail_enabled(self):
        """Return whether an administrator turned the detailed trace on.

        Reads ``DETAIL_PARAM`` in sudo; a missing or unreadable value is off.
        """
        value = self.env["ir.config_parameter"].sudo().get_param(DETAIL_PARAM, "False")
        return str2bool(value, default=False)

    @api.model
    def _trace_purge_enabled(self):
        """Return whether an administrator turned the exchange purge on.

        Reads ``PURGE_PARAM`` in sudo; a missing or unreadable value is off.
        """
        value = self.env["ir.config_parameter"].sudo().get_param(PURGE_PARAM, "False")
        return str2bool(value, default=False)

    @api.model
    def _trace_retention_days(self):
        """Return how many days an exchange is kept, as an int.

        ``RETENTION_DEFAULT`` replaces a stored value that is missing, not an
        integer, or outside ``RETENTION_BOUNDS``: a parameter edited by hand
        to ``0`` or below never makes the purge erase recent exchanges.
        """
        value = self.env["ir.config_parameter"].sudo().get_param(RETENTION_PARAM)
        try:
            days = int(value)
        except (TypeError, ValueError):
            return RETENTION_DEFAULT
        if not RETENTION_BOUNDS[0] <= days <= RETENTION_BOUNDS[1]:
            return RETENTION_DEFAULT
        return days

    @api.model
    def mobile_trace_settings(self):
        """Return the trace settings the app follows: ``{"detail": bool}``.

        The app calls it over ``/jsonrpc`` to know whether its entries may
        carry a summary of the changes. ``detail`` is always ``False`` for a
        caller who is not an internal user, whose entries ``mobile_trace``
        refuses anyway. Public: it returns nothing else.
        """
        detail = self.env.user._is_internal() and self._trace_detail_enabled()
        return {"detail": bool(detail)}

    @api.model
    def mobile_trace(self, entries, device_uuid=None, app_version=None):
        """Record the caller's exchanges ``entries`` and return how many.

        The app calls it over ``/jsonrpc`` with the device's key. Each entry
        is ``{"model", "res_id", "client_uuid", "event", "at"}``, ``at`` an
        ISO 8601 UTC time; only the first ``BATCH_LIMIT`` are read. ``send``
        and ``receive`` create or update the caller's row of a record the
        caller can read; ``delete`` updates an existing row only, the record
        being gone. ``device_uuid`` is credited only when it names an active
        device of the caller, ``app_version`` only when it holds 1 to
        ``APP_VERSION_MAX`` characters.

        Refused without an error, and not counted: a caller who is not an
        internal user, ``entries`` not a list, an entry malformed, of an
        unknown event or model, or naming a record missing or unreadable for
        the caller. A missing, malformed or future ``at`` counts as now.

        A ``send`` or ``receive`` entry may also carry ``changes``, the
        summary of ``_trace_changes``. It is stored on the exchange only when
        ``_trace_detail_enabled``, read once per call, is on; otherwise, or
        when it is invalid, it is ignored and the entry is still recorded.
        """
        if not self.env.user._is_internal() or not isinstance(entries, list):
            return 0
        detail = self._trace_detail_enabled()
        device = self.env["erplibre.mobile.device"]
        if isinstance(device_uuid, str):
            device = device.sudo().search(
                [
                    ("device_uuid", "=", device_uuid),
                    ("state", "=", "active"),
                    ("user_id", "=", self.env.uid),
                ],
                limit=1,
            )
        version = app_version.strip() if isinstance(app_version, str) else ""
        if len(version) > APP_VERSION_MAX:
            version = ""
        now = fields.Datetime.now()
        recorded = 0
        for entry in entries[:BATCH_LIMIT]:
            link = self._trace_link(entry)
            if not link:
                continue
            date = self._trace_date(entry.get("at"), now)
            changes = self._trace_changes(entry) if detail else {}
            link._trace_write(entry["event"], date, device, version or False, changes)
            recorded += 1
        return recorded

    @api.model
    def _trace_link(self, entry):
        """Return the caller's row, in sudo, that ``entry`` updates.

        Empty when ``entry`` is malformed, when a ``send`` or ``receive``
        names a record missing or unreadable for the caller, even one the
        caller already has a row for, or when a ``delete`` names a row the
        caller does not have. A ``send`` or ``receive`` without a row creates
        it in a savepoint: a row created meanwhile by a concurrent call breaks
        the unique constraint, and the search is run again.
        """
        if not isinstance(entry, dict):
            return self.browse()
        event = entry.get("event")
        client_uuid = entry.get("client_uuid")
        res_id = entry.get("res_id")
        model = entry.get("model")
        if (
            event not in dict(EVENTS)
            or not isinstance(client_uuid, str)
            or not CLIENT_UUID_RE.fullmatch(client_uuid)
            or not isinstance(res_id, int)
            or isinstance(res_id, bool)
            or res_id <= 0
            or not isinstance(model, str)
            or model not in self.env
        ):
            return self.browse()
        links = self.sudo()
        domain = [
            ("res_model", "=", model),
            ("res_id", "=", res_id),
            ("client_uuid", "=", client_uuid),
            ("user_id", "=", self.env.uid),
        ]
        if event == "delete":
            return links.search(domain, limit=1)
        # An abstract model has no table to query.
        if self.env[model]._abstract:
            return links.browse()
        record = self.env[model].browse(res_id).exists()
        if not record or not record.has_access("read"):
            return links.browse()
        link = links.search(domain, limit=1)
        if link:
            return link
        try:
            with self.env.cr.savepoint():
                return links.create(
                    {
                        "res_model": model,
                        "res_id": res_id,
                        "client_uuid": client_uuid,
                        "user_id": self.env.uid,
                    }
                )
        except IntegrityError:
            return links.search(domain, limit=1)

    @api.model
    def _trace_date(self, at, now):
        """Return ``at`` as a naive UTC datetime, ``now`` when unusable.

        The trailing ``Z`` and the fraction of a second are cut. A time
        after ``now`` is a phone clock ahead and counts as ``now``.
        """
        if not isinstance(at, str):
            return now
        try:
            date = fields.Datetime.to_datetime(at[:19].replace("T", " "))
        except (ValueError, TypeError):
            return now
        if not date or date > now:
            return now
        return date

    @api.model
    def _trace_changes(self, entry):
        """Return the event vals of the changes summary of ``entry``, or {}.

        ``entry["changes"]`` is ``{"fields": [...], "added": n, "changed":
        n, "moved": n, "removed": n}``: the names of ``TRACE_FIELDS`` the
        note changed and its paragraph counts, never their text. The vals
        are ``has_changes``, ``changed_fields`` (those names in
        ``TRACE_FIELDS`` order, comma-joined) and the four
        ``paragraphs_*`` counts. Empty on a ``delete``, and when the
        summary has another key set, a field name not a distinct string of
        ``TRACE_FIELDS``, or a count not an int (a bool is refused) within
        0..``CHANGES_COUNT_MAX``.
        """
        changes = entry.get("changes")
        if (
            entry.get("event") == "delete"
            or not isinstance(changes, dict)
            or set(changes) != {"fields", *CHANGES_COUNTS}
        ):
            return {}
        names = changes["fields"]
        # The type test comes before the membership test, and both before
        # the set: a name that is a list is unhashable and would raise.
        if (
            not isinstance(names, list)
            or not all(isinstance(name, str) and name in TRACE_FIELDS for name in names)
            or len(set(names)) != len(names)
        ):
            return {}
        counts = {}
        for key in CHANGES_COUNTS:
            count = changes[key]
            if (
                not isinstance(count, int)
                or isinstance(count, bool)
                or not 0 <= count <= CHANGES_COUNT_MAX
            ):
                return {}
            counts[f"paragraphs_{key}"] = count
        return {
            "has_changes": True,
            "changed_fields": ",".join(name for name in TRACE_FIELDS if name in names),
            **counts,
        }

    def _trace_write(self, event, date, device, version, changes=None):
        """Fold one exchange into the row ``self`` and log it, in sudo.

        The row keeps the earliest and latest dates; ``last_event`` follows
        the latest date, so an older exchange sent late does not replace it.
        The exchange also takes ``changes``, the vals of ``_trace_changes``.
        The log keeps the ``LOG_LIMIT`` newest exchanges of the row.
        """
        self.ensure_one()
        link = self.sudo()
        old_last = link.last_sync
        vals = {
            "first_sync": min(link.first_sync or date, date),
            "last_sync": max(old_last or date, date),
        }
        if not old_last or date >= old_last:
            vals["last_event"] = event
        if device:
            vals["device_id"] = device.id
        if version:
            vals["app_version"] = version
        link.write(vals)
        events = self.env["erplibre.mobile.sync.link.event"].sudo()
        events.create(
            {
                "link_id": link.id,
                "event": event,
                "date": date,
                "device_id": device.id,
                "app_version": version,
                **(changes or {}),
            }
        )
        events.search([("link_id", "=", link.id)], offset=LOG_LIMIT).unlink()


class ErplibreMobileSyncLinkEvent(models.Model):
    """One exchange of a sync link: what, when, from which phone and version.

    Written in sudo by ``mobile_trace`` only, which keeps the ``LOG_LIMIT``
    newest of each link. A user reads the exchanges of their own links; any
    other exchange is visible exactly when its link is.
    """

    _name = "erplibre.mobile.sync.link.event"
    _description = "ERPLibre mobile sync exchange"
    _order = "date desc, id desc"

    link_id = fields.Many2one(
        "erplibre.mobile.sync.link",
        required=True,
        index=True,
        ondelete="cascade",
        readonly=True,
    )
    event = fields.Selection(EVENTS, "Exchange", required=True, readonly=True)
    date = fields.Datetime(required=True, readonly=True)
    device_id = fields.Many2one(
        "erplibre.mobile.device",
        "Phone",
        index="btree_not_null",
        ondelete="set null",
        readonly=True,
    )
    app_version = fields.Char("App version", readonly=True)
    # Read and searched through the link in sudo, as every related field.
    # They reveal nothing more: an exchange is visible exactly when its link
    # is, and the ``_search`` below still restricts a search on them to the
    # exchanges of visible links.
    user_id = fields.Many2one(related="link_id.user_id", string="User")
    res_model = fields.Char(related="link_id.res_model", string="Model")
    # The changes summary of the entry, from ``_trace_changes``: stored only
    # when the detailed trace is on, never the changed text itself.
    has_changes = fields.Boolean("Changes recorded", readonly=True)
    changed_fields = fields.Char("Changed fields", readonly=True)
    paragraphs_added = fields.Integer("Paragraphs added", readonly=True)
    paragraphs_changed = fields.Integer("Paragraphs changed", readonly=True)
    paragraphs_moved = fields.Integer("Paragraphs moved", readonly=True)
    paragraphs_removed = fields.Integer("Paragraphs removed", readonly=True)
    changes_summary = fields.Char("Changes", compute="_compute_changes_summary")
    # The record of the link, computed for the reader as on the link.
    record_ref = fields.Reference(
        selection="_selection_record_models",
        string="Record",
        compute="_compute_record_ref",
    )

    @api.model
    def _selection_record_models(self):
        """Return the choices of ``record_ref``, those of the link."""
        return self.env["erplibre.mobile.sync.link"]._selection_record_models()

    @api.depends("link_id.record_ref")
    @api.depends_context("uid", "allowed_company_ids")
    def _compute_record_ref(self):
        """Copy the ``record_ref`` of the link, computed in the same env.

        Keyed by user and allowed companies like the link's, for the same
        reason: a value is never served to another reader.
        """
        for event in self:
            event.record_ref = event.link_id.record_ref

    def action_open_record(self):
        """Return the link's ``action_open_record``, its refusal included."""
        self.ensure_one()
        return self.link_id.action_open_record()

    @api.depends(
        "has_changes",
        "changed_fields",
        "paragraphs_added",
        "paragraphs_changed",
        "paragraphs_moved",
        "paragraphs_removed",
    )
    @api.depends_context("lang")
    def _compute_changes_summary(self):
        """Spell out the changes summary in the reader's language.

        Empty without ``has_changes``. Otherwise the labels of the changed
        fields, then the paragraph counts when one is above zero, or "No
        change". The language is a key of the cache: without it, the first
        reader's language would be served to every reader of the
        transaction. ``self.env._`` translates into that same context
        language, English without one, never the user's language that
        ``_`` guesses from the stack.
        """
        # The label of the wire name ``date`` is "Due date": the msgid
        # "Date" already translates the exchange's own date field.
        labels = {
            "title": self.env._("Title"),
            "tags": self.env._("Tags"),
            "date": self.env._("Due date"),
            "done": self.env._("Done"),
            "archived": self.env._("Archived"),
            "pinned": self.env._("Pinned"),
        }
        for event in self:
            if not event.has_changes:
                event.changes_summary = ""
                continue
            names = (event.changed_fields or "").split(",")
            parts = []
            fields_part = ", ".join(
                labels[name] for name in TRACE_FIELDS if name in names
            )
            if fields_part:
                parts.append(fields_part)
            counts = {key: event[f"paragraphs_{key}"] for key in CHANGES_COUNTS}
            if any(counts.values()):
                parts.append(
                    self.env._(
                        "Paragraphs: %(added)s added, %(changed)s changed, "
                        "%(moved)s moved, %(removed)s removed",
                        **counts,
                    )
                )
            event.changes_summary = "; ".join(parts) or self.env._("No change")

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None):
        """Restrict every search of a non-administrator to visible links.

        The link side is the query of the link's own ``_search``, its record
        rules and ``_visible_domain`` included. The record rules of this
        model are evaluated in sudo and cannot reach it.
        """
        if not self.env.is_system():
            links = self.env["erplibre.mobile.sync.link"]._search([])
            domain = expression.AND([domain, [("link_id", "in", links)]])
        return super()._search(domain, offset=offset, limit=limit, order=order)

    @api.model
    def _cron_purge_exchanges(self):
        """Delete, in sudo, every exchange older than the retention.

        Run daily by the cron ``ir_cron_erplibre_mobile_sync_purge_exchanges``
        and return how many exchanges it removed: 0, without searching, while
        ``_trace_purge_enabled`` is off. The retention, from
        ``_trace_retention_days``, applies to every exchange whatever the
        detail setting. The links stay, with their first and last sync.
        """
        links = self.env["erplibre.mobile.sync.link"]
        if not links._trace_purge_enabled():
            return 0
        days = links._trace_retention_days()
        cutoff = fields.Datetime.now() - timedelta(days=days)
        exchanges = self.sudo().search([("date", "<", cutoff)])
        count = len(exchanges)
        exchanges.unlink()
        return count

    def _check_access(self, operation):
        """Refuse, beyond the record rules, the exchanges ``_search`` hides."""
        result = super()._check_access(operation)
        if result or not any(self._ids) or self.env.is_system():
            return result
        forbidden = self - self.search([("id", "in", self.ids)])
        if forbidden:
            return forbidden, functools.partial(
                self.env["ir.rule"]._make_access_error, operation, forbidden
            )
        return None

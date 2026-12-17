# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import functools
import re
from datetime import datetime, timedelta, timezone

import lxml.html
from markupsafe import Markup, escape
from psycopg2 import IntegrityError

from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.osv import expression
from odoo.tools import html_sanitize, str2bool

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
# The margin around an exchange date at which its before/after reads the
# record: the phone's clock dates the exchange, the server's the revisions.
HISTORY_SKEW = timedelta(minutes=5)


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
    # Rebuilt on each read from what Odoo keeps of the record, never stored.
    history_html = fields.Html("Before and after", compute="_compute_history_html")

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

    def _history_window(self):
        """Return ``(start, end)``, the dates the before/after reads the record at.

        The windows of the exchanges of one link never overlap: each shows
        only the changes of its own exchange. ``start`` is
        ``_history_window_start``. ``end`` is the exchange date plus
        ``HISTORY_SKEW``, cut at the start of the next exchange of the same
        link when that comes first, so that the two windows meet. The
        neighbours are searched in sudo, within the link of ``self``.
        """
        self.ensure_one()
        start = self._history_window_start(self._history_neighbour("<"))
        end = self.date + HISTORY_SKEW
        following = self._history_neighbour(">")
        if following:
            end = min(end, following._history_window_start(self))
        return start, end

    def _history_window_start(self, previous):
        """Return the date the before of the exchange reads the record at.

        ``previous`` is the exchange of the same link just before ``self``,
        or an empty recordset. A ``receive`` starts at ``previous``, the
        change the phone received having been made since then, or at the
        exchange date minus ``HISTORY_SKEW`` when there is none. Any other
        event starts at the exchange date minus ``HISTORY_SKEW``, or halfway
        between ``previous`` and ``self`` when that is later. Starting
        earlier would count every web edit made since ``previous`` as part
        of the phone's send, and the change of ``previous`` itself.

        The exchange is dated by the phone's clock, its write by the
        server's, after the phone sent it: a phone clock behind the server
        dates a send before its own change. Halfway, rather than at
        ``previous``, leaves that change in the window of the exchange that
        made it as long as the clocks differ by less than half the time
        between the two exchanges. Beyond that, the change shows in the
        window of the next exchange.
        """
        self.ensure_one()
        if self.event == "receive":
            return previous.date if previous else self.date - HISTORY_SKEW
        start = self.date - HISTORY_SKEW
        if not previous:
            return start
        return max(start, previous.date + (self.date - previous.date) / 2)

    def _history_neighbour(self, operator):
        """Return, in sudo, the exchange of the link of ``self`` nearest
        before it (``operator`` ``"<"``) or after it (``">"``), or an empty
        recordset. Exchanges at the same date as ``self`` are not
        neighbours."""
        self.ensure_one()
        order = "date desc, id desc" if operator == "<" else "date asc, id asc"
        return self.sudo().search(
            [("link_id", "=", self.link_id.id), ("date", operator, self.date)],
            order=order,
            limit=1,
        )

    @api.model
    def _history_start(self, model_name):
        """Return when the html history of ``model_name`` began, or None.

        The history begins when the ``html_field_history`` field of the
        model is reflected, which creates its ``ir.model.data`` xmlids: the
        oldest non-empty ``create_date`` of those, all read in sudo. That
        column defaults to ``now()`` and a module update keeps it. The
        ``create_date`` of the ``ir.model.fields`` row is not used: the
        reflection writes that row with a raw upsert that leaves it NULL.
        None when the model has no such field, or no dated xmlid on it.
        """
        field = self.env["ir.model.fields"]._get(model_name, "html_field_history")
        if not field:
            return None
        xmlid = (
            self.env["ir.model.data"]
            .sudo()
            .search(
                [
                    ("model", "=", "ir.model.fields"),
                    ("res_id", "=", field.id),
                    ("create_date", "!=", False),
                ],
                order="create_date asc",
                limit=1,
            )
        )
        return xmlid.create_date or None

    @api.model
    def _html_at(self, record, field_name, when):
        """Return the content of the html field ``field_name`` of ``record``
        as of ``when``, a naive UTC datetime, or None when it is unknown.

        Rebuilt from the revisions of ``html_field_history``, newest first,
        each dated by ``create_date``: the content before the oldest revision
        dated after ``when`` is the content at ``when``, the current one when
        no revision is. None, the content being unknown, when the model has
        no html history, when the history start is unknown or after ``when``,
        when a revision date is unreadable, or when the oldest revision kept
        is after ``when`` without being the first one: the older revisions
        were dropped past the size limit, and the content before them is
        lost. Read in the env of ``record``, whose rights apply.
        """
        if "html_field_history" not in record._fields:
            return None
        start = self._history_start(record._name)
        if start is None or when < start:
            return None
        revisions = (record.html_field_history or {}).get(field_name) or []
        later = []
        for revision in revisions:
            date = self._revision_date(revision)
            if date is None:
                return None
            if date > when:
                later.append(revision["revision_id"])
        if not later:
            return record[field_name] or ""
        oldest = revisions[-1]
        if oldest["revision_id"] in later and oldest["revision_id"] > 1:
            return None
        return record.html_field_history_get_content_at_revision(field_name, min(later))

    @api.model
    def _revision_date(self, revision):
        """Return the ``create_date`` of an html revision as a naive UTC
        datetime, or None when it is missing or not an ISO 8601 time."""
        try:
            date = datetime.fromisoformat(revision["create_date"])
        except (KeyError, TypeError, ValueError):
            return None
        if date.tzinfo is not None:
            date = date.astimezone(timezone.utc).replace(tzinfo=None)
        return date

    def _history_parts(self):
        """Return the before/after of the exchange, or None.

        None when ``record_ref`` is empty: the record is deleted or the
        current user cannot read it. Otherwise ``{"description": [...] or
        None, "tracking": [...]}``. ``description`` holds, per versioned
        field of the record, ``{"field", "before", "after"}``, the label in
        the reader's language and the contents at both ends of
        ``_history_window``; it is None when the model has no versioned
        field or when one content is unknown. ``tracking`` holds the
        ``{"field", "old", "new"}`` of the tracking values of the record's
        messages dated within the window, start excluded, among those whose
        field the reader may read. The messages are searched in sudo, on the
        model and id of the readable record only.
        """
        self.ensure_one()
        record = self.record_ref
        if not record:
            return None
        start, end = self._history_window()
        names = []
        if "html_field_history" in record._fields:
            names = record._get_versioned_fields()
        description = None
        if names:
            labels = record.fields_get(names, ["string"])
            description = []
            for name in names:
                before = self._html_at(record, name, start)
                after = self._html_at(record, name, end)
                if before is None or after is None:
                    description = None
                    break
                description.append(
                    {"field": labels[name]["string"], "before": before, "after": after}
                )
        tracking = []
        if "mail.message" in self.env and "message_ids" in record._fields:
            messages = (
                self.env["mail.message"]
                .sudo()
                .search(
                    [
                        ("model", "=", record._name),
                        ("res_id", "=", record.id),
                        ("date", ">", start),
                        ("date", "<=", end),
                    ]
                )
            )
            values = messages.tracking_value_ids._filter_has_field_access(self.env)
            tracking = [
                {
                    "field": value["changedField"],
                    "old": value["oldValue"]["value"],
                    "new": value["newValue"]["value"],
                }
                for value in values._tracking_value_format()
            ]
        return {"description": description, "tracking": tracking}

    @api.depends("link_id.record_ref", "date", "event")
    @api.depends_context("uid", "allowed_company_ids", "lang")
    def _compute_history_html(self):
        """Render ``_history_parts`` as html, in the reader's language.

        Each content goes through ``html_sanitize``, every other text is
        escaped. The user, the allowed companies and the language key the
        cache: what the dialog shows depends on what the reader may read,
        and a value computed for a first reader is never served to another.
        """
        for event in self:
            event.history_html = event._render_history(event._history_parts())

    def _render_history(self, parts):
        """Return the html of ``parts``, the result of ``_history_parts``.

        Only what changed is shown: a description whose
        ``_history_visible`` content is the same at both ends of the window
        is left out, and so is a tracking value whose old and new read the
        same. When a known description and the tracking both leave nothing,
        a single line says so in place of both sections. An unknown
        description still shows « History unavailable », above the tracked
        fields. The window note always closes the html.
        """
        if parts is None:
            return Markup("<p>%s</p>") % self.env._(
                "The record of this exchange is deleted or you cannot read it."
            )
        description = parts["description"]
        if description is not None:
            description = [
                item
                for item in description
                if self._history_visible(item["before"])
                != self._history_visible(item["after"])
            ]
        tracking = [
            value
            for value in parts["tracking"]
            if self._history_value(value["old"]) != self._history_value(value["new"])
        ]
        html = []
        if description is None:
            html.append(
                Markup("<p><em>%s</em></p>") % self.env._("History unavailable")
            )
        for item in description or []:
            html.append(Markup("<h5>%s</h5>") % item["field"])
            html.append(
                Markup(
                    '<div class="row"><div class="col-6"><h6>%s</h6>%s</div>'
                    '<div class="col-6"><h6>%s</h6>%s</div></div>'
                )
                % (
                    self.env._("Before"),
                    html_sanitize(item["before"]),
                    self.env._("After"),
                    html_sanitize(item["after"]),
                )
            )
        if description == [] and not tracking:
            html.append(
                Markup("<p>%s</p>") % self.env._("No visible change in this window.")
            )
        else:
            html.append(self._render_tracking(tracking))
        if self.event == "receive":
            note = self.env._(
                "Before: the record at the previous exchange of this note, or "
                "5 minutes before this reception. After: the record 5 minutes "
                "after, or when the next exchange of this note begins if that "
                "comes first."
            )
        else:
            note = self.env._(
                "Before: the record 5 minutes before this exchange, or halfway "
                "between the previous exchange of this note and this one if "
                "that is closer. After: the record 5 minutes after, or when "
                "the next exchange of this note begins if that comes first."
            )
        html.append(Markup('<p class="text-muted">%s</p>') % note)
        return Markup("").join(html)

    def _render_tracking(self, tracking):
        """Return the html of the tracked fields section of ``tracking``,
        the rows to show: a table of them, or a line saying none changed."""
        html = [Markup("<h5>%s</h5>") % self.env._("Tracked fields")]
        if tracking:
            rows = Markup("").join(
                Markup("<tr><td>%s</td><td>%s</td><td>%s</td></tr>")
                % (
                    value["field"],
                    self._history_value(value["old"]),
                    self._history_value(value["new"]),
                )
                for value in tracking
            )
            html.append(
                Markup(
                    '<table class="table table-sm"><thead><tr><th></th>'
                    "<th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table>"
                )
                % (self.env._("Before"), self.env._("After"), rows)
            )
        else:
            html.append(Markup("<p>%s</p>") % self.env._("No tracked field changed."))
        return Markup("").join(html)

    @api.model
    def _history_visible(self, content):
        """Return the html ``content`` reduced to what a reader sees, to
        compare two contents, never to display.

        ``content`` goes through ``html_sanitize``; every element of class
        ``d-none``, hidden by Odoo, is dropped with its children, its tail
        text kept: the paragraph the app writes its client marker in is one.
        Whitespace runs collapse to one space, and whitespace next to a tag
        is removed, so that a change of layout alone compares equal.
        """
        sanitized = html_sanitize(content or "")
        if not sanitized:
            return ""
        root = lxml.html.fragment_fromstring(sanitized, create_parent="div")
        for node in root.xpath(
            "//*[contains(concat(' ', normalize-space(@class), ' '), ' d-none ')]"
        ):
            node.drop_tree()
        text = re.sub(r"\s+", " ", lxml.html.tostring(root, encoding="unicode"))
        return re.sub(r"\s*(<[^>]+>)\s*", r"\1", text).strip()

    @api.model
    def _history_value(self, value):
        """Return a tracked value as text, empty for False or None."""
        if value is False or value is None:
            return ""
        return escape(str(value))

    def action_view_history(self):
        """Return the dialog action of the exchange's before/after.

        Raise ``AccessError`` when ``record_ref`` is empty: the record is
        deleted or the current user cannot read it.
        """
        self.ensure_one()
        if not self.record_ref:
            raise AccessError(
                self.env._("You cannot read the record of this exchange.")
            )
        form = self.env.ref(
            "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_form_history"
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Before and after"),
            "res_model": self._name,
            "res_id": self.id,
            "views": [(form.id, "form")],
            "target": "new",
        }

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

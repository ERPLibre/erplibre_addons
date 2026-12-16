# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models

# A revoked device counts as recent for this many days.
RECENT_REVOCATION_DAYS = 7
# Refused pairing requests are counted over this many hours.
FAILURE_WINDOW_HOURS = 24


class ErplibreMobileDashboard(models.Model):
    """Home page of the ERPLibre Mobile application.

    One shared record (``mobile_dashboard``) that every user opens; its
    figures are computed at each read, in the reader's environment, so the
    record rules of ``erplibre.mobile.device`` give a user their own devices
    and an administrator every device. The computes depend on ``uid``: the
    field cache keys them by user, and two users reading the record in one
    transaction never see each other's figures.
    """

    _name = "erplibre.mobile.dashboard"
    _description = "ERPLibre mobile dashboard"

    name = fields.Char(required=True, translate=True)
    active_device_count = fields.Integer(
        string="Active phones", compute="_compute_device_figures"
    )
    pending_device_count = fields.Integer(
        string="Pending pairings", compute="_compute_device_figures"
    )
    revoked_recent_count = fields.Integer(
        string="Revoked in the last 7 days", compute="_compute_device_figures"
    )
    last_activity = fields.Datetime(
        string="Last sync",
        compute="_compute_device_figures",
        help="Latest contact of one of the phones with the server, set at "
        "each synchronization.",
    )
    device_ids = fields.Many2many(
        "erplibre.mobile.device",
        string="Last sync per user",
        compute="_compute_device_figures",
        help="For each user, the active phone that synchronized last.",
    )
    pairing_failure_count = fields.Integer(
        string="Pairing refusals (24 h)",
        compute="_compute_pairing_failure_count",
        groups="base.group_system",
        help="Failed requests on the pairing routes, as counted by their "
        "rate limit, over the last 24 hours.",
    )

    @api.model
    def _today_start_utc(self):
        """Return today's local midnight as a naive UTC datetime.

        Today is the current date in the timezone of the user (UTC when the
        user has none), so a record stored at 01:00 UTC belongs to the
        previous day of a user five hours behind UTC.
        """
        tz = pytz.timezone(self.env.user.tz or "UTC")
        local_date = pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()
        midnight = tz.localize(datetime.combine(local_date, time.min))
        return midnight.astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def _device_domains(self):
        """Return the device domain of each figure, keyed by filter name.

        The keys are the values a stat button puts in the context key
        ``mobile_device_filter``.
        """
        since = fields.Datetime.now() - timedelta(days=RECENT_REVOCATION_DAYS)
        return {
            "active": [("state", "=", "active")],
            "pending": [("state", "=", "pending")],
            "revoked_recent": [("state", "=", "revoked"), ("revoked_at", ">=", since)],
        }

    @api.depends_context("uid")
    def _compute_device_figures(self):
        Device = self.env["erplibre.mobile.device"]
        domains = self._device_domains()
        counts = {key: Device.search_count(domain) for key, domain in domains.items()}
        [(last_activity,)] = Device._read_group([], aggregates=["last_activity:max"])
        # Sorted newest first, a device without activity last: the first
        # device met for a user is the one that synchronized last.
        latest = {}
        for device in Device.search(
            domains["active"], order="last_activity desc nulls last, id desc"
        ):
            latest.setdefault(device.user_id, device)
        devices = Device.union(*latest.values())
        for dashboard in self:
            dashboard.active_device_count = counts["active"]
            dashboard.pending_device_count = counts["pending"]
            dashboard.revoked_recent_count = counts["revoked_recent"]
            dashboard.last_activity = last_activity
            dashboard.device_ids = devices

    @api.depends_context("uid")
    def _compute_pairing_failure_count(self):
        # No user has an access right on the attempts: only the field's
        # group guards the figure, and the count runs in sudo.
        since = fields.Datetime.now() - timedelta(hours=FAILURE_WINDOW_HOURS)
        count = (
            self.env["erplibre.mobile.pairing.attempt"]
            .sudo()
            .search_count([("create_date", ">=", since)])
        )
        for dashboard in self:
            dashboard.pairing_failure_count = count

    def action_open_devices(self):
        """Open the devices behind the figure of a stat button.

        The button names its figure in the context key
        ``mobile_device_filter``; the action replaces the device action's
        default filter with that figure's domain, so the list shows the
        devices the figure counts.
        """
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "erplibre_mobile_pairing.action_erplibre_mobile_device"
        )
        action["domain"] = self._device_domains()[
            self.env.context["mobile_device_filter"]
        ]
        action["context"] = {}
        return action

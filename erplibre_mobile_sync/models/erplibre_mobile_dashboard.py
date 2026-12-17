# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ErplibreMobileDashboard(models.Model):
    """Sync figures of the ERPLibre Mobile dashboard.

    Computed in the reader's environment: the searches of the link and
    exchange models restrict a user to their own rows (and to the rows a
    bridge opens to them), an administrator reads every row. The compute
    depends on ``uid``, so two users reading the shared record in one
    transaction never see each other's figures.
    """

    _inherit = "erplibre.mobile.dashboard"

    sync_link_count = fields.Integer(
        string="Synced records",
        compute="_compute_sync_figures",
        help="Links between a note of the app and an Odoo record.",
    )
    sync_last = fields.Datetime(
        string="Last traced exchange",
        compute="_compute_sync_figures",
        help="Latest exchange the app traced, on any of the links.",
    )
    sync_exchange_today_count = fields.Integer(
        string="Exchanges today",
        compute="_compute_sync_figures",
        help="Exchanges traced since midnight, in the user's timezone. Each "
        "link keeps its 20 newest exchanges only.",
    )

    @api.depends_context("uid")
    def _compute_sync_figures(self):
        Link = self.env["erplibre.mobile.sync.link"]
        link_count = Link.search_count([])
        [(last_sync,)] = Link._read_group([], aggregates=["last_sync:max"])
        today_count = self.env["erplibre.mobile.sync.link.event"].search_count(
            self._exchanges_today_domain()
        )
        for dashboard in self:
            dashboard.sync_link_count = link_count
            dashboard.sync_last = last_sync
            dashboard.sync_exchange_today_count = today_count

    @api.model
    def _exchanges_today_domain(self):
        """Return the domain of the exchanges dated today for the user."""
        return [("date", ">=", self._today_start_utc())]

    def action_open_sync_links(self):
        """Open the sync links the figure ``sync_link_count`` counts."""
        return self.env["ir.actions.act_window"]._for_xml_id(
            "erplibre_mobile_sync.action_erplibre_mobile_sync_link"
        )

    def action_open_sync_exchanges_today(self):
        """Open the exchanges the figure ``sync_exchange_today_count`` counts."""
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "erplibre_mobile_sync.action_erplibre_mobile_sync_link_event"
        )
        action["domain"] = self._exchanges_today_domain()
        return action

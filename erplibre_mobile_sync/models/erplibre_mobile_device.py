# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ErplibreMobileDevice(models.Model):
    """Sync figures of a paired device, and the buttons that open them.

    Counted in the reader's environment: the searches of the link and
    exchange models keep a user to the rows they may read (their own, plus
    the rows a bridge opens to them), an administrator reads every row. The
    figures of one device therefore depend on who reads them, and on the
    companies whose records the rules of a bridge let through.
    """

    _inherit = "erplibre.mobile.device"

    sync_link_count = fields.Integer(
        string="Syncs",
        compute="_compute_sync_counts",
        help="Sync links whose latest exchange came from this phone.",
    )
    sync_exchange_count = fields.Integer(
        string="Exchanges",
        compute="_compute_sync_counts",
        help="Exchanges traced from this phone. Each link keeps its 20 newest "
        "exchanges only.",
    )

    @api.depends_context("uid", "allowed_company_ids")
    def _compute_sync_counts(self):
        domain = [("device_id", "in", self.ids)]
        link_counts = dict(
            self.env["erplibre.mobile.sync.link"]._read_group(
                domain, ["device_id"], ["__count"]
            )
        )
        exchange_counts = dict(
            self.env["erplibre.mobile.sync.link.event"]._read_group(
                domain, ["device_id"], ["__count"]
            )
        )
        for device in self:
            device.sync_link_count = link_counts.get(device._origin, 0)
            device.sync_exchange_count = exchange_counts.get(device._origin, 0)

    def action_open_sync_links(self):
        """Open the sync links ``sync_link_count`` counts, latest sync first.

        Each link opens on its form, with its own exchanges.
        """
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "erplibre_mobile_sync.action_erplibre_mobile_sync_link"
        )
        action["domain"] = [("device_id", "=", self.id)]
        return action

    def action_open_sync_exchanges(self):
        """Open the exchanges ``sync_exchange_count`` counts, latest first."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "erplibre_mobile_sync.action_erplibre_mobile_sync_link_event"
        )
        action["domain"] = [("device_id", "=", self.id)]
        return action

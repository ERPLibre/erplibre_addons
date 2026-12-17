# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ErplibreMobileDashboard(models.Model):
    """GPS track figures of the ERPLibre Mobile dashboard.

    The figures count the reader's own tracks (``create_uid``), not every
    track they may read. The compute depends on ``uid``, so two
    users reading the shared record in one transaction never see each
    other's figures. Both fields, like the buttons that show them, exist
    only for the GPS track group.
    """

    _inherit = "erplibre.mobile.dashboard"

    track_today_count = fields.Integer(
        string="My tracks today",
        compute="_compute_track_figures",
        groups="geo_track.group_geo_track_user",
        help="Your GPS tracks started since midnight, in your timezone.",
    )
    track_today_km = fields.Float(
        string="My km today",
        digits=(16, 1),
        compute="_compute_track_figures",
        groups="geo_track.group_geo_track_user",
        help="Distance of your GPS tracks started since midnight, in your " "timezone.",
    )

    @api.depends_context("uid")
    def _compute_track_figures(self):
        [(count, distance_m)] = self.env["geo.track"]._read_group(
            self._tracks_today_domain(), aggregates=["__count", "distance_m:sum"]
        )
        for dashboard in self:
            dashboard.track_today_count = count
            dashboard.track_today_km = (distance_m or 0.0) / 1000

    @api.model
    def _tracks_today_domain(self):
        """Return the domain of the user's own tracks started today."""
        return [
            ("create_uid", "=", self.env.uid),
            ("started_at", ">=", self._today_start_utc()),
        ]

    def action_open_tracks_today(self):
        """Open, map first, the tracks the figures of today count."""
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "geo_track.action_geo_track"
        )
        action["domain"] = self._tracks_today_domain()
        return action

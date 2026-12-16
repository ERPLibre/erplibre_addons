# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ErplibreMobileDashboard(models.Model):
    """GPS track figures of the ERPLibre Mobile dashboard.

    Computed in the reader's environment: the record rules of ``geo.track``
    give a user the tracks they recorded (and those a manager bridge opens
    to them), an administrator every track. The compute depends on ``uid``,
    so two users reading the shared record in one transaction never see
    each other's figures.
    """

    _inherit = "erplibre.mobile.dashboard"

    track_today_count = fields.Integer(
        string="Tracks today",
        compute="_compute_track_figures",
        help="GPS tracks started since midnight, in the user's timezone.",
    )
    track_today_km = fields.Float(
        string="Km today",
        digits=(16, 1),
        compute="_compute_track_figures",
        help="Distance of the GPS tracks started since midnight, in the "
        "user's timezone.",
    )

    @api.depends_context("uid")
    def _compute_track_figures(self):
        # _read_group searches through the record rules of geo.track: the
        # figures cover the tracks the reader can read, and no other.
        [(count, distance_m)] = self.env["geo.track"]._read_group(
            self._tracks_today_domain(), aggregates=["__count", "distance_m:sum"]
        )
        for dashboard in self:
            dashboard.track_today_count = count
            dashboard.track_today_km = (distance_m or 0.0) / 1000

    @api.model
    def _tracks_today_domain(self):
        """Return the domain of the tracks started today for the user."""
        return [("started_at", ">=", self._today_start_utc())]

    def action_open_tracks_today(self):
        """Open, map first, the tracks the figures of today count."""
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "geo_track.action_geo_track"
        )
        action["domain"] = self._tracks_today_domain()
        return action

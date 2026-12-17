# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import Command, fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    geo_track_ids = fields.Many2many(
        "geo.track",
        "crm_lead_geo_track_rel",
        "lead_id",
        "geo_track_id",
        string="GPS Tracks",
        copy=False,
        groups="geo_track.group_geo_track_user",
    )

    def action_view_geo_tracks(self):
        """Open the GPS Tracks map on the tracks of this opportunity."""
        self.ensure_one()
        return self.geo_track_ids._map_action()

    def _merge_dependences(self, opportunities):
        """Tie the tracks of the merged `opportunities` to `self`, the
        opportunity that remains; the merge then deletes them.

        The links are read and written in sudo: geo_track_ids exists only
        for the GPS track group, and a salesperson outside it merges
        opportunities too. Nothing of the tracks reaches the merging user,
        whose rights on the opportunities the merge has already checked.
        """
        super()._merge_dependences(opportunities)
        tracks = opportunities.sudo().geo_track_ids
        if tracks:
            self.sudo().geo_track_ids = [Command.link(track.id) for track in tracks]

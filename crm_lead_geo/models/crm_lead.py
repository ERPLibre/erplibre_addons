# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    geo_track_ids = fields.Many2many(
        "geo.track",
        "crm_lead_geo_track_rel",
        "lead_id",
        "geo_track_id",
        string="GPS Tracks",
        copy=False,
    )

    def action_view_geo_tracks(self):
        """Open the GPS Tracks map on the tracks of this opportunity."""
        self.ensure_one()
        return self.geo_track_ids._map_action()

    def _merge_get_fields_specific(self):
        """A merge skips many2many fields: the opportunity that remains
        gathers the tracks of the merged ones, which the merge deletes.

        The tracks are read in sudo: the merging user reads only some of
        them, and a track left out would lose its link with the deleted
        opportunity, whoever recorded it."""
        fields_info = super()._merge_get_fields_specific()
        fields_info["geo_track_ids"] = lambda fname, leads: [
            (4, track.id) for track in leads.sudo().geo_track_ids
        ]
        return fields_info

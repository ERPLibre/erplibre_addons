# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class GeoTrack(models.Model):
    _inherit = "geo.track"

    lead_ids = fields.Many2many(
        "crm.lead",
        "crm_lead_geo_track_rel",
        "geo_track_id",
        "lead_id",
        string="Opportunities",
        copy=False,
    )

    def _geo_track_link_fields(self):
        """A track linked to an opportunity, even an archived one, is not
        orphan."""
        return super()._geo_track_link_fields() + ["lead_ids"]

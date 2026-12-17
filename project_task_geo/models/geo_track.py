# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class GeoTrack(models.Model):
    _inherit = "geo.track"

    task_ids = fields.Many2many(
        "project.task",
        "project_task_geo_track_rel",
        "geo_track_id",
        "task_id",
        string="Tasks",
        copy=False,
    )

    def _geo_track_link_fields(self):
        """A track linked to a task, even an archived one, is not orphan."""
        return super()._geo_track_link_fields() + ["task_ids"]

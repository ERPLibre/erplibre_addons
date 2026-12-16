# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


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

    @api.model
    def _geo_track_manager_links(self):
        """A project manager reads the tracks of the tasks they read."""
        return super()._geo_track_manager_links() + [
            ("task_ids", "project.group_project_manager")
        ]

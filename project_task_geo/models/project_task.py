# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = "project.task"

    geo_track_ids = fields.Many2many(
        "geo.track",
        "project_task_geo_track_rel",
        "task_id",
        "geo_track_id",
        string="GPS Tracks",
        copy=False,
        groups="geo_track.group_geo_track_user",
    )

    def action_view_geo_tracks(self):
        """Open the GPS Tracks map on the tracks of this task."""
        self.ensure_one()
        return self.geo_track_ids._map_action()

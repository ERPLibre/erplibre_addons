# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = "project.task"

    # Read through the rules of erplibre.mobile.sync.link: a user lists their
    # own rows, a project manager and an administrator every row of the task.
    mobile_sync_link_ids = fields.One2many(
        "erplibre.mobile.sync.link",
        "res_id",
        string="Mobile sync",
        domain=[("res_model", "=", "project.task")],
        readonly=True,
    )

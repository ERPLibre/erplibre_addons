# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    # Read through the access of erplibre.mobile.sync.link: a user lists
    # their own rows, a sales manager every row of a lead they can read, an
    # administrator every row.
    mobile_sync_link_ids = fields.One2many(
        "erplibre.mobile.sync.link",
        "res_id",
        string="Mobile sync",
        domain=[("res_model", "=", "crm.lead")],
        readonly=True,
    )

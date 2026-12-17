# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, models


class ErplibreMobileSyncLink(models.Model):
    _inherit = "erplibre.mobile.sync.link"

    @api.model
    def _shared_record_models(self):
        """Add ``crm.lead``: the sales manager rule of this module grants its rows,
        ``_visible_domain`` keeps those of a lead the reader can read."""
        return super()._shared_record_models() + ["crm.lead"]

# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models


class CrmLead(models.Model):
    """The opportunity keeps the history of what a mobile note writes.

    ``html.field.history.mixin`` stores a revision of ``description`` at
    each write that changes it, from the update of this module on: the
    before/after of a sync exchange is rebuilt from those revisions. The
    mixin requires a sanitized field, which ``description`` is.
    """

    _name = "crm.lead"
    _inherit = ["crm.lead", "html.field.history.mixin"]

    # The fields a note writes, besides its notes, logged in the chatter at
    # each change from the update of this module on: the before/after of a
    # sync exchange reads them from mail tracking. Only a changed value is
    # logged, so a send that rewrites the same title, tags and date adds
    # nothing.
    name = fields.Char(tracking=True)
    tag_ids = fields.Many2many(tracking=True)
    date_deadline = fields.Date(tracking=True)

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

    def _get_versioned_fields(self):
        """Return the html fields whose revisions the mixin keeps."""
        return ["description"]

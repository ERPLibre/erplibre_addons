# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import fields, models

from .res_users import TOTP_MAIL_ENABLED_PARAM


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    erplibre_mobile_totp_mail_enabled = fields.Boolean(
        "Email 2FA for pairing",
        config_parameter=TOTP_MAIL_ENABLED_PARAM,
        help="Users under email two-factor authentication pair a phone by "
        "login: the app asks Odoo to email them the code.",
    )

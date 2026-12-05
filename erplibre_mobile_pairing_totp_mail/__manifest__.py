# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Pairing - Email 2FA",
    "summary": "Pair the ERPLibre mobile app as a user under Odoo's email 2FA",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["erplibre_mobile_pairing", "auth_totp_mail_enforce"],
    "data": ["views/res_config_settings_views.xml"],
    "installable": True,
    "auto_install": True,
    "application": False,
}

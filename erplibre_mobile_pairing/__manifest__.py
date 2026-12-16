# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Pairing",
    "summary": "Pair the ERPLibre mobile app with per-device expiring API keys",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.1.0",
    "license": "AGPL-3",
    "depends": ["base_setup", "auth_totp", "auth_signup"],
    "external_dependencies": {"python": ["qrcode"]},
    "data": [
        "security/erplibre_mobile_pairing_security.xml",
        "security/ir.model.access.csv",
        "views/res_config_settings_views.xml",
        "wizard/erplibre_mobile_pairing_wizard_views.xml",
        "wizard/erplibre_mobile_device_revoke_wizard_views.xml",
        "views/erplibre_mobile_device_views.xml",
        "data/erplibre_mobile_dashboard_data.xml",
        "views/erplibre_mobile_dashboard_views.xml",
        "views/erplibre_mobile_menus.xml",
        "views/res_users_views.xml",
        "data/ir_cron_data.xml",
    ],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": True,
}

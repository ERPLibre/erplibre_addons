# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Sync",
    "summary": "Wake the owners' phones when a declared model changes, "
    "and trace who syncs each record",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.4.0",
    "license": "AGPL-3",
    "depends": ["erplibre_mobile_pairing"],
    "data": [
        "security/ir.model.access.csv",
        "security/erplibre_mobile_sync_security.xml",
        "data/ir_cron_data.xml",
        "views/erplibre_mobile_sync_link_views.xml",
        "views/erplibre_mobile_dashboard_views.xml",
        "views/erplibre_mobile_device_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "installable": True,
    "auto_install": False,
    "application": False,
}

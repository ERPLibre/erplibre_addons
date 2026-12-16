# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Gateway Menu",
    "summary": "The mobile gateway menu inside the ERPLibre Mobile application",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["erplibre_mobile_pairing", "erplibre_mobile_gateway"],
    "data": ["views/menus.xml"],
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "auto_install": True,
    "application": False,
}

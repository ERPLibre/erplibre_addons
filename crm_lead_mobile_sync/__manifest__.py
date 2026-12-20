# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "ERPLibre Mobile Sync on Opportunities",
    "summary": "Mobile sync tab on the opportunity: who syncs it from the app",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "Technical",
    "version": "18.0.1.2.0",
    "license": "AGPL-3",
    "depends": ["erplibre_mobile_sync", "crm", "web_editor"],
    "data": [
        "security/crm_lead_mobile_sync_security.xml",
        "views/crm_lead_views.xml",
    ],
    "installable": True,
    "auto_install": True,
    "application": False,
}

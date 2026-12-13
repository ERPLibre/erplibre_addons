# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "GPS Tracks on Opportunities",
    "summary": "Links GPS tracks to CRM opportunities, with a Tracks tab and a map",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "GeoBI",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["geo_track", "crm"],
    "data": [
        "views/crm_lead_views.xml",
    ],
    "installable": True,
    "application": False,
}

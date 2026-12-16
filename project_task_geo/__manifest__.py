# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "GPS Tracks on Tasks",
    "summary": "Links GPS tracks to project tasks, with a Tracks tab and a map",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "GeoBI",
    "version": "18.0.1.1.0",
    "license": "AGPL-3",
    "depends": ["geo_track", "project"],
    "data": [
        "security/project_task_geo_security.xml",
        "views/project_task_views.xml",
    ],
    "installable": True,
    "application": False,
}

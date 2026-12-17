# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "GPS Tracks",
    "summary": "GPS tracks stored as PostGIS lines, written in longitude/latitude",
    "author": "TechnoLibre",
    "website": "https://erplibre.ca",
    "category": "GeoBI",
    "version": "18.0.1.2.0",
    "license": "AGPL-3",
    "depends": ["base_geoengine"],
    "data": [
        "security/geo_track_security.xml",
        "security/ir.model.access.csv",
        "views/geo_track_views.xml",
    ],
    "installable": True,
    "application": False,
}

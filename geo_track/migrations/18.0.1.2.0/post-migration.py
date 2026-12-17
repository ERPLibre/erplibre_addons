# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import SUPERUSER_ID, api

from odoo.addons.geo_track.upgrade import grant_group_to_track_authors


def migrate(cr, version):
    """On an update from before the GPS track group, give it to the users
    who already created a track."""
    grant_group_to_track_authors(api.Environment(cr, SUPERUSER_ID, {}))

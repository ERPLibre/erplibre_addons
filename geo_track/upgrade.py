# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import Command


def grant_group_to_track_authors(env):
    """Give the GPS track group to every internal user who created a track.

    The group replaces the access every internal user had: a user who
    already records tracks keeps uploading them after the update. A portal
    or public author (``share``) is left out, as the group implies
    ``base.group_user``. Returns those internal authors, members before or
    granted now.
    """
    group = env.ref("geo_track.group_geo_track_user")
    groups = env["geo.track"].sudo()._read_group([], groupby=["create_uid"])
    authors = env["res.users"].union(*(user for (user,) in groups))
    authors = authors.filtered(lambda user: not user.share)
    if authors:
        group.sudo().write({"users": [Command.link(user.id) for user in authors]})
    return authors

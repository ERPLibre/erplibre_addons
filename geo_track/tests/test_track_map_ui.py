# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from odoo.tests import HttpCase, tagged


def _example_line(i):
    """A short MultiLineString near longitude 0, latitude 45, shifted by i."""
    return json.dumps(
        {
            "type": "MultiLineString",
            "coordinates": [[[0.0 + i * 0.01, 45.0], [0.01 + i * 0.01, 45.01]]],
        }
    )


@tagged("post_install", "-at_install")
class TestTrackMapUi(HttpCase):
    def test_track_map_tour(self):
        """The map of action_geo_track, in a real browser.

        The tour proves that the derived geoengine view loads on the real
        action, that each row's checkbox and Hide all drive the rows' state,
        and that a search typed in the control panel shows every track
        again. The tracks are created as admin so that My tracks, the
        action's default filter, lists them.
        """
        admin = self.env.ref("base.user_admin")
        Track = self.env["geo.track"].with_user(admin)
        for i, letter in enumerate("ABC"):
            Track.create(
                {
                    "name": f"Example track {letter}",
                    "geometry_lonlat": _example_line(i),
                }
            )
        self.start_tour(
            "/odoo/action-geo_track.action_geo_track",
            "geo_track_map",
            login="admin",
            timeout=180,
        )

    def test_track_form_tour(self):
        """The form of a track draws its line on a map with an area.

        The geo_track_line widget renders even when nothing sizes its
        wrapper; only a real browser sees that the map is then 0 px high
        and draws nothing.
        """
        track = self.env["geo.track"].create(
            {"name": "Example track A", "geometry_lonlat": _example_line(0)}
        )
        self.start_tour(
            f"/odoo/action-geo_track.action_geo_track/{track.id}",
            "geo_track_form",
            login="admin",
            timeout=180,
        )

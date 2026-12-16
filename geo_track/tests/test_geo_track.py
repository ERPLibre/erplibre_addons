# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from lxml import etree
from psycopg2.errors import UniqueViolation

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user
from odoo.tools import mute_logger

# (1°, 1°) and (2°, 2°) in EPSG:3857, as PostGIS projects them.
ONE_DEGREE_3857 = (111319.491, 111325.143)
TWO_DEGREES_3857 = (222638.982, 222684.209)


@tagged("post_install", "-at_install")
class TestGeoTrack(TransactionCase):
    def _lonlat(self, coords):
        return json.dumps({"type": "MultiLineString", "coordinates": coords})

    def _track(self, coords, **vals):
        vals.setdefault("name", "Track")
        return self.env["geo.track"].create(
            dict(vals, geometry_lonlat=self._lonlat(coords))
        )

    def test_lonlat_write_is_stored_in_3857(self):
        track = self._track([[[0, 0], [1, 1]], [[2, 2], [3, 3]]])
        track.invalidate_recordset()
        geoms = track.geometry.geoms
        self.assertEqual(len(geoms), 2)
        for got, expected in (
            (geoms[0].coords[1], ONE_DEGREE_3857),
            (geoms[1].coords[0], TWO_DEGREES_3857),
        ):
            self.assertAlmostEqual(got[0], expected[0], places=2)
            self.assertAlmostEqual(got[1], expected[1], places=2)

    def test_lonlat_reads_back_in_4326(self):
        track = self._track([[[0, 0], [1, 1]], [[2, 2], [3, 3]]])
        track.invalidate_recordset()
        position = json.loads(track.geometry_lonlat)["coordinates"][0][1]
        self.assertAlmostEqual(position[0], 1, places=6)
        self.assertAlmostEqual(position[1], 1, places=6)

    def test_rejects_outside_web_mercator(self):
        with self.assertRaises(ValidationError):
            self._track([[[0, 0], [0, 85.1]]])

    def test_rejects_out_of_range_longitude(self):
        with self.assertRaises(ValidationError):
            self._track([[[200, 0], [1, 1]]])

    def test_rejects_integer_too_large_for_a_float(self):
        with self.assertRaises(ValidationError):
            self._track([[[10**400, 0], [1, 1]]])

    def test_rejects_other_geometry_types(self):
        with self.assertRaises(ValidationError):
            self.env["geo.track"].create(
                {
                    "name": "Point",
                    "geometry_lonlat": json.dumps(
                        {"type": "Point", "coordinates": [1, 1]}
                    ),
                }
            )
        with self.assertRaises(ValidationError):
            self._track([[[1, 1]]])

    def test_empty_coordinates_clear_geometry(self):
        track = self._track([[[0, 0], [1, 1]]])
        self.assertTrue(track.geometry)
        track.geometry_lonlat = self._lonlat([])
        self.assertFalse(track.geometry)

    def test_client_uuid_unique(self):
        self._track([[[0, 0], [1, 1]]], client_uuid="u-1")
        with self.assertRaises(UniqueViolation), self.cr.savepoint():
            with mute_logger("odoo.sql_db"):
                self._track([[[0, 0], [1, 1]]], client_uuid="u-1")

    def test_unlink_orphans_deletes_unlinked(self):
        track = self._track([[[0, 0], [1, 1]]])
        track_id = track.id
        self.assertEqual(track.unlink_orphans(), [track_id])
        self.assertFalse(track.exists())
        self.assertEqual(self.env["geo.track"].browse(track_id).unlink_orphans(), [])

    def test_client_uuid_has_a_single_index(self):
        self.env.cr.execute(
            """
            SELECT count(*) FROM pg_indexes
             WHERE tablename = 'geo_track' AND indexdef LIKE '%%client_uuid%%'
            """
        )
        self.assertEqual(self.env.cr.fetchone()[0], 1)

    def test_unlink_orphans_needs_unlink_access(self):
        portal = new_test_user(self.env, login="geo_portal", groups="base.group_portal")
        orphan = self._track([[[0, 0], [1, 1]]])
        missing_id = orphan.copy().id
        self.env["geo.track"].browse(missing_id).unlink()
        tracks_as_portal = self.env["geo.track"].with_user(portal)
        for track_id in (orphan.id, missing_id):
            with self.assertRaises(AccessError):
                tracks_as_portal.browse(track_id).unlink_orphans()
        self.assertTrue(orphan.exists())

    def test_internal_users_own_their_tracks(self):
        author = new_test_user(
            self.env, login="geo_author@example.org", groups="base.group_user"
        )
        other = new_test_user(
            self.env, login="geo_other@example.org", groups="base.group_user"
        )
        portal = new_test_user(
            self.env, login="geo_portal@example.org", groups="base.group_portal"
        )
        track = (
            self.env["geo.track"]
            .with_user(author)
            .create(
                {"name": "Own", "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])}
            )
        )
        self.env.invalidate_all()
        as_other = track.with_user(other)
        self.assertFalse(
            self.env["geo.track"].with_user(other).search([("id", "=", track.id)])
        )
        with self.assertRaises(AccessError):
            as_other.read(["name"])
        with self.assertRaises(AccessError):
            as_other.write({"name": "Renamed"})
        with self.assertRaises(AccessError):
            as_other.unlink()
        with self.assertRaises(AccessError):
            track.with_user(portal).read(["name"])
        self.env.invalidate_all()
        as_author = track.with_user(author)
        self.assertEqual(as_author.read(["name"])[0]["name"], "Own")
        as_author.write({"name": "Renamed"})
        self.assertEqual(track.name, "Renamed")
        as_author.unlink()
        self.assertFalse(track.exists())

    def test_admin_reads_and_writes_every_track(self):
        author = new_test_user(
            self.env, login="geo_author@example.org", groups="base.group_user"
        )
        admin = self.env.ref("base.user_admin")
        track = (
            self.env["geo.track"]
            .with_user(author)
            .create(
                {"name": "Own", "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])}
            )
        )
        self.env.invalidate_all()
        as_admin = track.with_user(admin)
        self.assertEqual(
            self.env["geo.track"].with_user(admin).search([("id", "=", track.id)]),
            track,
        )
        self.assertEqual(as_admin.read(["name"])[0]["name"], "Own")
        as_admin.write({"name": "Renamed by admin"})
        self.assertEqual(track.name, "Renamed by admin")
        as_admin.unlink()
        self.assertFalse(track.exists())

    def test_search_view_filters(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        for name in ("mine", "group_user", "group_day"):
            self.assertTrue(arch.xpath(f"//filter[@name='{name}']"), name)

    def test_geoengine_view_loads(self):
        user = new_test_user(self.env, login="geo_viewer", groups="base.group_user")
        tracks = self.env["geo.track"].with_user(user)
        arch = tracks.get_view(view_type="geoengine")["arch"]
        self.assertIn("<geoengine", arch)
        layers = tracks.get_geoengine_layers()
        self.assertEqual(
            [layer["geo_field_id"][1] for layer in layers["actives"]], ["geometry"]
        )
        self.assertEqual(
            [layer["raster_type"] for layer in layers["backgrounds"]], ["osm"]
        )
        self.assertEqual(tracks.get_edit_info_for_geo_column("geometry")["srid"], 3857)

    def test_action_opens_map_first(self):
        action = self.env.ref("geo_track.action_geo_track")
        self.assertEqual(action.view_mode.split(",")[0], "geoengine")

    def test_map_action_domain(self):
        first = self._track([[[0, 0], [1, 1]]], name="First")
        second = self._track([[[2, 2], [3, 3]]], name="Second")
        action = (first | second)._map_action()
        self.assertEqual(action["res_model"], "geo.track")
        self.assertEqual(action["domain"], [("id", "in", [first.id, second.id])])

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(["geo_track"], ["fr_CA"])
        tracks_fr = self.env["geo.track"].with_context(lang="fr_CA")
        action = self.env.ref("geo_track.action_geo_track")
        self.assertEqual(action.with_context(lang="fr_CA").name, "Traces GPS")
        strings = tracks_fr.fields_get(["started_at"], ["string"])
        self.assertEqual(strings["started_at"]["string"], "Début")
        with self.assertRaisesRegex(ValidationError, "MultiLineString GeoJSON"):
            tracks_fr._lonlat_to_wkt('{"type": "Point", "coordinates": [1, 1]}')

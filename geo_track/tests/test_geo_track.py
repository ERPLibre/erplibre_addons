# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import importlib.util
import json

from lxml import etree
from psycopg2.errors import UniqueViolation

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user
from odoo.tools import file_path, mute_logger
from odoo.tools.safe_eval import safe_eval

GROUP = "geo_track.group_geo_track_user"
GROUPS = f"base.group_user,{GROUP}"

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

    def test_group_members_have_all_rights(self):
        author = new_test_user(self.env, login="geo_author", groups=GROUPS)
        other = new_test_user(self.env, login="geo_other", groups=GROUPS)
        portal = new_test_user(self.env, login="geo_portal", groups="base.group_portal")
        tracks_as_author = self.env["geo.track"].with_user(author)
        track = tracks_as_author.create(
            {"name": "Shared", "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])}
        )
        self.env.invalidate_all()
        tracks_as_other = self.env["geo.track"].with_user(other)
        self.assertEqual(tracks_as_other.search([("id", "=", track.id)]), track)
        as_other = track.with_user(other)
        self.assertEqual(as_other.read(["name"])[0]["name"], "Shared")
        as_other.write({"name": "Renamed"})
        self.assertEqual(track.name, "Renamed")
        with self.assertRaises(AccessError):
            track.with_user(portal).read(["name"])
        as_other.unlink()
        self.assertFalse(track.exists())

    def test_internal_user_outside_group_has_no_access(self):
        author = new_test_user(self.env, login="geo_author", groups=GROUPS)
        outsider = new_test_user(
            self.env, login="geo_outsider", groups="base.group_user"
        )
        self.assertFalse(outsider.has_group(GROUP))
        track = (
            self.env["geo.track"]
            .with_user(author)
            .create(
                {"name": "Own", "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])}
            )
        )
        tracks_as_outsider = self.env["geo.track"].with_user(outsider)
        self.assertFalse(tracks_as_outsider.has_access("read"))
        with self.assertRaises(AccessError):
            tracks_as_outsider.search([])
        with self.assertRaises(AccessError):
            track.with_user(outsider).read(["name"])
        with self.assertRaises(AccessError):
            tracks_as_outsider.create({"name": "Refused"})

    def test_group_in_its_category_and_implied_by_administrators(self):
        group = self.env.ref(GROUP)
        self.assertEqual(
            group.category_id, self.env.ref("geo_track.module_category_geo_track")
        )
        self.assertIn(self.env.ref("base.group_user"), group.implied_ids)
        self.assertIn(group, self.env.ref("base.group_system").implied_ids)
        self.assertTrue(self.env.ref("base.user_admin").has_group(GROUP))
        new_admin = new_test_user(
            self.env, login="geo_admin", groups="base.group_system"
        )
        self.assertTrue(new_admin.has_group(GROUP))

    def test_upgrade_grants_group_to_track_authors(self):
        author = new_test_user(self.env, login="geo_author", groups="base.group_user")
        bystander = new_test_user(
            self.env, login="geo_bystander", groups="base.group_user"
        )
        portal = new_test_user(self.env, login="geo_portal", groups="base.group_portal")
        # Tracks recorded before the group existed: written in sudo, which
        # keeps the author as create_uid.
        for user in (author, portal):
            self.env["geo.track"].with_user(user).sudo().create(
                {"name": "Before", "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])}
            )
        self.assertFalse(author.has_group(GROUP))
        path = file_path("geo_track/migrations/18.0.1.2.0/post-migration.py")
        spec = importlib.util.spec_from_file_location("geo_track_post_120", path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, "18.0.1.1.0")
        self.env.invalidate_all()
        self.assertTrue(author.has_group(GROUP))
        self.assertFalse(bystander.has_group(GROUP))
        self.assertFalse(portal.has_group(GROUP))
        self.assertTrue(portal.share)
        self.assertTrue(
            self.env["geo.track"].with_user(author).search([("name", "=", "Before")])
        )

    def test_search_view_filters(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        for name in ("mine", "all", "group_user", "group_day"):
            self.assertTrue(arch.xpath(f"//filter[@name='{name}']"), name)

    def test_form_draws_track_in_its_colour(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="form")["arch"]
        )
        self.assertEqual(
            arch.xpath("//field[@name='geometry']")[0].get("widget"), "geo_track_line"
        )

    def test_action_opens_on_my_tracks(self):
        author = new_test_user(self.env, login="geo_author", groups=GROUPS)
        other = new_test_user(self.env, login="geo_other", groups=GROUPS)
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "geo_track.action_geo_track"
        )
        context = safe_eval(action["context"], {"uid": author.id})
        self.assertEqual(context.get("search_default_mine"), 1)
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        mine = arch.xpath("//filter[@name='mine']")[0]
        # The web client groups consecutive filters and ORs a group's
        # filters; a <field> or <separator> between the two, added by any
        # inheriting view, would AND All tracks with My tracks.
        following = [e for e in mine.itersiblings() if isinstance(e.tag, str)]
        self.assertEqual(
            (following[0].tag, following[0].get("name")), ("filter", "all")
        )
        own, theirs = (
            self.env["geo.track"]
            .with_user(user)
            .create({"name": name, "geometry_lonlat": self._lonlat([[[0, 0], [1, 1]]])})
            for user, name in ((author, "Own"), (other, "Theirs"))
        )
        domain = safe_eval(mine.get("domain"), {"uid": author.id})
        self.assertEqual(
            self.env["geo.track"]
            .with_user(author)
            .search(domain + [("id", "in", (own | theirs).ids)]),
            own,
        )
        every = arch.xpath("//filter[@name='all']")[0]
        self.assertEqual(
            self.env["geo.track"]
            .with_user(author)
            .search(
                safe_eval(every.get("domain")) + [("id", "in", (own | theirs).ids)]
            ),
            own | theirs,
        )

    def test_geoengine_view_loads(self):
        user = new_test_user(self.env, login="geo_viewer", groups=GROUPS)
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

    def test_map_view_is_the_track_map(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="geoengine")["arch"]
        )
        self.assertEqual(arch.get("js_class"), "geo_track_geoengine")

    def test_action_opens_map_first(self):
        action = self.env.ref("geo_track.action_geo_track")
        self.assertEqual(action.view_mode.split(",")[0], "geoengine")

    def test_map_action_domain(self):
        first = self._track([[[0, 0], [1, 1]]], name="First")
        second = self._track([[[2, 2], [3, 3]]], name="Second")
        action = (first | second)._map_action()
        self.assertEqual(action["res_model"], "geo.track")
        self.assertEqual(action["domain"], [("id", "in", [first.id, second.id])])
        # Opened from a task or an opportunity, no default filter hides a
        # track another user recorded.
        self.assertEqual(action["context"], {})

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(["geo_track"], ["fr_CA"])
        tracks_fr = self.env["geo.track"].with_context(lang="fr_CA")
        action = self.env.ref("geo_track.action_geo_track")
        self.assertEqual(action.with_context(lang="fr_CA").name, "Traces GPS")
        strings = tracks_fr.fields_get(["started_at"], ["string"])
        self.assertEqual(strings["started_at"]["string"], "Début")
        group = self.env.ref(GROUP).with_context(lang="fr_CA")
        self.assertEqual(group.name, "Utilisateur")
        self.assertEqual(group.category_id.name, "Traces GPS")
        with self.assertRaisesRegex(ValidationError, "MultiLineString GeoJSON"):
            tracks_fr._lonlat_to_wkt('{"type": "Point", "coordinates": [1, 1]}')

    def test_fr_ca_map_strings(self):
        from odoo.tools.translate import code_translations

        web = code_translations.get_web_translations("geo_track", "fr_CA")
        messages = {message["id"]: message["string"] for message in web["messages"]}
        self.assertEqual(messages.get("Show all"), "Tout montrer")
        self.assertEqual(messages.get("Hide all"), "Tout cacher")
        self.assertEqual(messages.get("Show on the map"), "Montrer sur la carte")

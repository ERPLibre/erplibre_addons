# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime, timedelta

from odoo import fields
from odoo.tests import freeze_time, tagged
from odoo.tests.common import TransactionCase, new_test_user

PREFIX = "erplibre_mobile_geo_track."
GROUP = "geo_track.group_geo_track_user"


@tagged("post_install", "-at_install")
class TestMobileGeoTrack(TransactionCase):
    """The GPS tracks in the ERPLibre Mobile application."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env,
            login="geo_mobile_user@example.org",
            groups=f"base.group_user,{GROUP}",
            tz="America/Toronto",
        )
        cls.other = new_test_user(
            cls.env,
            login="geo_mobile_other@example.org",
            groups=f"base.group_user,{GROUP}",
        )
        cls.outsider = new_test_user(
            cls.env, login="geo_mobile_outsider@example.org", groups="base.group_user"
        )
        cls.admin = cls.env.ref("base.user_admin")
        cls.dash = cls.env.ref("erplibre_mobile_pairing.mobile_dashboard")

    def _track(self, user, started_at, distance_m):
        """Create, as ``user``, a track started at ``started_at``."""
        return (
            self.env["geo.track"]
            .with_user(user)
            .create(
                {
                    "name": "Example track",
                    "started_at": started_at,
                    "distance_m": distance_m,
                }
            )
        )

    def test_menu_in_app(self):
        menu = self.env.ref(PREFIX + "menu_erplibre_mobile_geo_track")
        self.assertEqual(
            menu.parent_id,
            self.env.ref("erplibre_mobile_pairing.menu_erplibre_mobile_root"),
        )
        self.assertEqual(menu.action, self.env.ref("geo_track.action_geo_track"))
        visible = self.env["ir.ui.menu"].with_user(self.user)._visible_menu_ids()
        self.assertIn(menu.id, visible)

    def test_user_outside_group_sees_neither_menu_nor_figures(self):
        menu = self.env.ref(PREFIX + "menu_erplibre_mobile_geo_track")
        visible = self.env["ir.ui.menu"].with_user(self.outsider)._visible_menu_ids()
        self.assertNotIn(menu.id, visible)
        self.assertIn(
            self.env.ref("erplibre_mobile_pairing.menu_erplibre_mobile_root").id,
            visible,
        )
        dashboards = self.env["erplibre.mobile.dashboard"].with_user(self.outsider)
        fields_seen = dashboards.fields_get()
        self.assertNotIn("track_today_count", fields_seen)
        self.assertNotIn("track_today_km", fields_seen)
        arch = dashboards.get_view(view_type="form")["arch"]
        self.assertNotIn("action_open_tracks_today", arch)
        # The dashboard still opens, its other figures read.
        self._track(self.user, fields.Datetime.now(), 2500)
        self.env.invalidate_all()
        data = self.dash.with_user(self.outsider).web_read(
            {"name": {}, "active_device_count": {}}
        )
        self.assertEqual(data[0]["id"], self.dash.id)

    def test_figures_shown_to_group_members(self):
        arch = (
            self.env["erplibre.mobile.dashboard"]
            .with_user(self.user)
            .get_view(view_type="form")["arch"]
        )
        self.assertIn("action_open_tracks_today", arch)
        self.assertIn("track_today_count", arch)

    def test_track_today_counts_local_day(self):
        with freeze_time("2026-07-15 03:30:00"):
            # 21:00 in Toronto, today; 23:00 in Toronto, the day before.
            self._track(self.user, datetime(2026, 7, 15, 1, 0), 2500)
            self._track(self.user, datetime(2026, 7, 14, 3, 0), 1000)
            self.env.invalidate_all()
            dash = self.dash.with_user(self.user)
            self.assertEqual(dash.track_today_count, 1)
            self.assertEqual(dash.track_today_km, 2.5)

    def test_track_figures_count_own_tracks(self):
        now = fields.Datetime.now()
        self._track(self.user, now, 2500)
        self._track(self.other, now, 4000)
        self._track(self.other, now, 1000)
        self.env.invalidate_all()
        # The user reads the other's tracks, and counts only their own.
        self.assertEqual(
            self.env["geo.track"].with_user(self.user).search_count([]),
            self.env["geo.track"].sudo().search_count([]),
        )
        dash_user = self.dash.with_user(self.user)
        self.assertEqual(dash_user.track_today_count, 1)
        self.assertEqual(dash_user.track_today_km, 2.5)

        # Same record and transaction: the other user, then the
        # administrator, count their own tracks, never the user's figures.
        dash_other = self.dash.with_user(self.other)
        self.assertEqual(dash_other.track_today_count, 2)
        self.assertEqual(dash_other.track_today_km, 5.0)
        dash_admin = self.dash.with_user(self.admin)
        start = dash_admin._today_start_utc()
        self.assertEqual(
            dash_admin.track_today_count,
            self.env["geo.track"]
            .sudo()
            .search_count(
                [("create_uid", "=", self.admin.id), ("started_at", ">=", start)]
            ),
        )
        # And the user, again without invalidation, their own figures.
        self.assertEqual(dash_user.track_today_count, 1)

    def test_tracks_today_action(self):
        now = fields.Datetime.now()
        self._track(self.user, now, 2500)
        start = self.dash.with_user(self.user)._today_start_utc()
        self._track(self.user, start - timedelta(hours=1), 1000)
        self.env.invalidate_all()
        dash = self.dash.with_user(self.user)
        action = dash.action_open_tracks_today()
        self.assertEqual(action["res_model"], "geo.track")
        self.assertEqual(action["view_mode"].split(",")[0], "geoengine")
        self._track(self.other, now, 4000)
        self.assertEqual(dash.track_today_count, 1)
        self.assertEqual(
            self.env["geo.track"].with_user(self.user).search_count(action["domain"]),
            dash.track_today_count,
        )

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_geo_track"], ["fr_CA"]
        )
        menu = (
            self.env["ir.ui.menu"]
            .with_context(lang="fr_CA")
            .browse(self.env.ref(PREFIX + "menu_erplibre_mobile_geo_track").id)
        )
        self.assertEqual(menu.name, "Traces GPS")
        dash_fr = self.env["erplibre.mobile.dashboard"].with_context(lang="fr_CA")
        field = "track_today_count"
        self.assertEqual(
            dash_fr.fields_get([field], ["string"])[field]["string"],
            "Mes traces aujourd'hui",
        )

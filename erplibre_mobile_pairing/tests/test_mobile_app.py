# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime, timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import freeze_time, tagged

from .common import PairingCommon

PREFIX = "erplibre_mobile_pairing."
# Context key of a stat button -> the dashboard figure it opens.
FIGURE_BY_FILTER = {
    "active": "active_device_count",
    "pending": "pending_device_count",
    "revoked_recent": "revoked_recent_count",
}


@tagged("post_install", "-at_install")
class TestMobileApp(PairingCommon):
    def setUp(self):
        super().setUp()
        self.dash = self.env.ref(PREFIX + "mobile_dashboard")
        self.Device = self.env["erplibre.mobile.device"]

    def _visible(self, user):
        return self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()

    def test_app_root_menu(self):
        module = self.env["ir.module.module"].search(
            [("name", "=", "erplibre_mobile_pairing")]
        )
        self.assertTrue(module.application)
        root = self.env.ref(PREFIX + "menu_erplibre_mobile_root")
        self.assertEqual(
            root.web_icon, "erplibre_mobile_pairing,static/description/icon.png"
        )
        self.assertTrue(root.web_icon_data)
        self.assertEqual(
            root.action, self.env.ref(PREFIX + "action_erplibre_mobile_dashboard")
        )
        menus = [
            root,
            self.env.ref(PREFIX + "menu_erplibre_mobile_dashboard"),
            self.env.ref(PREFIX + "menu_erplibre_mobile_app_device"),
        ]
        for user in (self.user_a, self.admin):
            visible = self._visible(user)
            for menu in menus:
                self.assertIn(menu.id, visible, f"{menu.name} for {user.login}")
        # A portal user has no read right on menus at all: sudo lifts that
        # right only, the group filter still reads the portal user's groups.
        portal_visible = (
            self.env["ir.ui.menu"]
            .with_user(self.user_portal)
            .sudo()
            ._visible_menu_ids()
        )
        self.assertNotIn(root.id, portal_visible)

    def test_configuration_menu_admin_only(self):
        config = self.env.ref(PREFIX + "menu_erplibre_mobile_config")
        self.assertIn(config.id, self._visible(self.admin))
        self.assertNotIn(config.id, self._visible(self.user_a))
        settings_menu = self.env.ref(PREFIX + "menu_erplibre_mobile_device")
        self.assertEqual(settings_menu.parent_id, self.env.ref("base.menu_users"))

    def test_dashboard_figures_per_user(self):
        now = fields.Datetime.now()
        a1 = self._device(self.user_a, last_activity=now - timedelta(hours=2))
        a2 = self._device(self.user_a, last_activity=now - timedelta(hours=1))
        self._device(self.user_a, state="pending")
        b1 = self._device(self.user_b)
        self._device(self.user_b, state="revoked", revoked_at=now - timedelta(days=1))
        self._device(self.user_b, state="revoked", revoked_at=now - timedelta(days=10))
        self.env.invalidate_all()

        dash_a = self.dash.with_user(self.user_a)
        self.assertEqual(dash_a.active_device_count, 2)
        self.assertEqual(dash_a.pending_device_count, 1)
        self.assertEqual(dash_a.revoked_recent_count, 0)
        self.assertEqual(dash_a.last_activity, a2.last_activity)
        self.assertEqual(dash_a.device_ids, a2)

        # Same record, same transaction, no invalidation: the administrator
        # reads every device.
        dash_admin = self.dash.with_user(self.admin)
        domains = self.dash._device_domains()
        for key, figure in FIGURE_BY_FILTER.items():
            self.assertEqual(
                dash_admin[figure],
                self.Device.sudo().search_count(domains[key]),
                figure,
            )
        self.assertGreaterEqual(dash_admin.revoked_recent_count, 1)
        self.assertLessEqual(a2 | b1, dash_admin.device_ids)
        self.assertNotIn(a1, dash_admin.device_ids)

        # And the user again reads their own figures, not the cached ones.
        dash_a = self.dash.with_user(self.user_a)
        self.assertEqual(dash_a.active_device_count, 2)
        self.assertEqual(dash_a.pending_device_count, 1)
        self.assertEqual(dash_a.revoked_recent_count, 0)
        self.assertEqual(dash_a.device_ids, a2)

    def test_device_action_matches_figure(self):
        now = fields.Datetime.now()
        self._device(self.user_a)
        self._device(self.user_a, state="pending")
        self._device(self.user_a, state="pending")
        self._device(self.user_a, state="revoked", revoked_at=now - timedelta(days=2))
        self._device(self.user_b)
        self.env.invalidate_all()
        dash_a = self.dash.with_user(self.user_a)
        for key, figure in FIGURE_BY_FILTER.items():
            action = dash_a.with_context(mobile_device_filter=key).action_open_devices()
            self.assertEqual(action["res_model"], "erplibre.mobile.device")
            self.assertEqual(action["context"], {})
            self.assertEqual(
                self.Device.with_user(self.user_a).search_count(action["domain"]),
                dash_a[figure],
                key,
            )
            self.assertTrue(dash_a[figure], key)

    def test_pairing_failures_admin_only(self):
        self.env.invalidate_all()
        before = self.dash.with_user(self.admin).pairing_failure_count
        Attempt = self.env["erplibre.mobile.pairing.attempt"].sudo()
        Attempt.create({"route": "example/claim"})
        Attempt.create({"route": "example/login"})
        old = Attempt.create({"route": "example/claim"})
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE erplibre_mobile_pairing_attempt SET create_date = %s WHERE id = %s",
            (fields.Datetime.now() - timedelta(days=2), old.id),
        )
        self.env.invalidate_all()
        self.assertEqual(
            self.dash.with_user(self.admin).pairing_failure_count, before + 2
        )
        with self.assertRaises(AccessError):
            self.dash.with_user(self.user_a).read(["pairing_failure_count"])

    def test_today_start_follows_user_tz(self):
        with freeze_time("2026-07-15 03:30:00"):
            self.user_a.tz = "America/Toronto"
            self.assertEqual(
                self.dash.with_user(self.user_a)._today_start_utc(),
                datetime(2026, 7, 14, 4, 0),
            )
            self.user_a.tz = False
            self.assertEqual(
                self.dash.with_user(self.user_a)._today_start_utc(),
                datetime(2026, 7, 15, 0, 0),
            )

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_pairing"], ["fr_CA"]
        )
        Menu = self.env["ir.ui.menu"].with_context(lang="fr_CA")
        for xmlid, name in (
            ("menu_erplibre_mobile_dashboard", "Tableau de bord"),
            ("menu_erplibre_mobile_app_device", "Appareils jumelés"),
            ("menu_erplibre_mobile_root", "ERPLibre Mobile"),
        ):
            menu = Menu.browse(self.env.ref(PREFIX + xmlid).id)
            self.assertEqual(menu.name, name)
        dash_fr = self.env["erplibre.mobile.dashboard"].with_context(lang="fr_CA")
        self.assertEqual(
            dash_fr.fields_get(["active_device_count"], ["string"])[
                "active_device_count"
            ]["string"],
            "Téléphones actifs",
        )

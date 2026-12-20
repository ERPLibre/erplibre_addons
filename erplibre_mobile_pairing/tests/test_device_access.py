# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from ..const import DEFAULTS
from .common import PairingCommon


@tagged("post_install", "-at_install")
class TestDeviceAccess(PairingCommon):
    def test_settings_defaults(self):
        self.assertEqual(
            self.env["erplibre.mobile.device"]._get_pairing_settings(),
            {
                "key_lifetime_days": 30,
                "reconfirm_days": 90,
                "auto_sync": False,
                "poll_interval_minutes": 5,
                "ntfy_url": "",
                "ntfy_publish_token": "",
                "ntfy_subscribe_token": "",
                "ntfy_topic_prefix": "erplibre-",
                "revoke_offers_password_reset": False,
                "block_revoked_hardware": False,
            },
        )

    def test_settings_roundtrip(self):
        self.env["res.config.settings"].create(
            {
                "erplibre_mobile_key_lifetime_days": 45,
                "erplibre_mobile_reconfirm_days": 120,
                "erplibre_mobile_auto_sync": True,
                "erplibre_mobile_poll_interval": "15",
                "erplibre_mobile_ntfy_url": "https://ntfy.example.org",
                "erplibre_mobile_ntfy_publish_token": "tk_publish_example",
                "erplibre_mobile_ntfy_subscribe_token": "tk_read_example",
                "erplibre_mobile_ntfy_topic_prefix": "demo-",
                "erplibre_mobile_revoke_offers_password_reset": True,
                "erplibre_mobile_block_revoked_hardware": True,
            }
        ).execute()
        self.assertEqual(
            self.env["erplibre.mobile.device"]._get_pairing_settings(),
            {
                "key_lifetime_days": 45,
                "reconfirm_days": 120,
                "auto_sync": True,
                "poll_interval_minutes": 15,
                "ntfy_url": "https://ntfy.example.org",
                "ntfy_publish_token": "tk_publish_example",
                "ntfy_subscribe_token": "tk_read_example",
                "ntfy_topic_prefix": "demo-",
                "revoke_offers_password_reset": True,
                "block_revoked_hardware": True,
            },
        )

    def test_settings_bounds(self):
        cases = [
            {"erplibre_mobile_key_lifetime_days": 6},
            {"erplibre_mobile_key_lifetime_days": 366},
            {"erplibre_mobile_reconfirm_days": 0},
            {"erplibre_mobile_ntfy_topic_prefix": "bad prefix!"},
            {"erplibre_mobile_ntfy_url": "ftp://ntfy.example.org"},
        ]
        for vals in cases:
            with self.subTest(vals=vals):
                settings = self.env["res.config.settings"].create(vals)
                with self.assertRaises(ValidationError):
                    settings.execute()

    def test_auto_sync_untick_with_true_default(self):
        # An unticked box is stored as "False" and reads back as False, even
        # where the default is True: a deleted parameter would bring the
        # default back.
        ICP = self.env["ir.config_parameter"].sudo()
        Settings = self.env["res.config.settings"]
        with patch.dict(DEFAULTS, {"auto_sync": True}):
            self.assertTrue(Settings.create({}).erplibre_mobile_auto_sync)
            Settings.create({"erplibre_mobile_auto_sync": False}).execute()
            self.assertEqual(
                ICP.get_param("erplibre_mobile_pairing.auto_sync"), "False"
            )
            self.assertFalse(Settings.create({}).erplibre_mobile_auto_sync)
            self.assertFalse(
                self.env["erplibre.mobile.device"]._get_pairing_settings()["auto_sync"]
            )
            Settings.create({"erplibre_mobile_auto_sync": True}).execute()
            self.assertEqual(ICP.get_param("erplibre_mobile_pairing.auto_sync"), "True")
            self.assertTrue(Settings.create({}).erplibre_mobile_auto_sync)

    def test_auto_sync_unknown_value_falls_back(self):
        # A stored value that is not a boolean reads as the default, on the
        # settings screen as in the pairing settings.
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.auto_sync", "sometimes"
        )
        Settings = self.env["res.config.settings"]
        Device = self.env["erplibre.mobile.device"]
        for default in (False, True):
            with (
                self.subTest(default=default),
                patch.dict(DEFAULTS, {"auto_sync": default}),
            ):
                self.assertEqual(Settings.create({}).erplibre_mobile_auto_sync, default)
                self.assertEqual(Device._get_pairing_settings()["auto_sync"], default)

    def test_short_stored_lifetime_ignored(self):
        # A lifetime stored under the bound (an older value, a direct write)
        # falls back to the default instead of renewing at every sync.
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.key_lifetime_days", "3"
        )
        settings = self.env["erplibre.mobile.device"]._get_pairing_settings()
        self.assertEqual(settings["key_lifetime_days"], 30)

    def test_user_sees_only_own_devices(self):
        device_a = self._device(self.user_a)
        self._device(self.user_b)
        Device = self.env["erplibre.mobile.device"]
        self.assertEqual(Device.with_user(self.user_a).search([]), device_a)

    def test_admin_sees_all(self):
        devices = self._device(self.user_a) | self._device(self.user_b)
        Device = self.env["erplibre.mobile.device"]
        self.assertEqual(Device.with_user(self.admin).search([]), devices)

    def test_user_cannot_write_create_unlink(self):
        device = self._device(self.user_a).with_user(self.user_a)
        with self.assertRaises(AccessError):
            device.write({"name": "Renamed phone"})
        with self.assertRaises(AccessError):
            device.create({"name": "Other phone", "user_id": self.user_a.id})
        with self.assertRaises(AccessError):
            device.unlink()

    def test_code_hash_not_readable(self):
        device = self._device(self.user_a)
        with self.assertRaises(AccessError):
            device.with_user(self.user_a).read(["code_hash"])

    def test_device_uuid_unique(self):
        device = self._device(self.user_a)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            self._device(self.user_b, device_uuid=device.device_uuid)

    def test_reconfirm_deadline(self):
        device = self._device(self.user_a, confirmed_at=datetime(2026, 12, 4, 12, 0))
        self.assertEqual(device.reconfirm_deadline, datetime(2027, 3, 4, 12, 0))

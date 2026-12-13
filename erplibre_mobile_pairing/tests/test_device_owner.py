# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.tests import tagged

from .common import PairingCommon


@tagged("post_install", "-at_install")
class TestDeviceOwner(PairingCommon):
    def setUp(self):
        super().setUp()
        self.device, self.key = self.env["erplibre.mobile.device"]._pair(
            self.user_a, {}
        )

    def test_archived_user_devices_revoked(self):
        self.user_a.sudo().active = False
        self.assertEqual(self.device.sudo().state, "revoked")
        self.assertFalse(self.device.sudo().hardware_blocked)
        # Reactivated, the user pairs again: the key does not come back.
        self.user_a.sudo().active = True
        self.assertFalse(self.device._check_key(self.key))

    def test_demoted_user_devices_revoked(self):
        portal = self.env.ref("base.group_portal")
        self.user_a.sudo().write({"groups_id": [(6, 0, [portal.id])]})
        self.assertEqual(self.device.sudo().state, "revoked")
        self.assertFalse(self.device._check_key(self.key))

    def test_other_write_keeps_devices(self):
        self.user_a.sudo().name = "Pair A renamed"
        self.assertEqual(self.device.sudo().state, "active")
        self.assertTrue(self.device._check_key(self.key))

    def test_cron_revokes_devices_of_non_internal_owners(self):
        # Written from the group side, the change never reaches the users'
        # write: the cron catches it.
        self.env.ref("base.group_user").sudo().write({"users": [(3, self.user_a.id)]})
        self.assertFalse(self.user_a._is_internal())
        self.assertEqual(self.device.sudo().state, "active")
        self.env["erplibre.mobile.device"]._cron_expire_keys()
        self.assertEqual(self.device.sudo().state, "revoked")
        self.assertFalse(self.device._check_key(self.key))

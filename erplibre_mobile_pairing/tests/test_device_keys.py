# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import xmlrpc.client
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import get_db_name
from odoo.tools import mute_logger

from odoo.addons.base.models.res_users import KEY_CRYPT_CONTEXT

from .. import uninstall_hook
from .common import PairingHttpCase


@tagged("post_install", "-at_install")
class TestDeviceKeys(PairingHttpCase):
    def setUp(self):
        super().setUp()
        self.device_a = self._device(self.user_a)

    def _read_login(self, key):
        """Read user_a's login over XML-RPC, authenticated by ``key``."""
        return self.xmlrpc_object.execute_kw(
            get_db_name(),
            self.user_a.id,
            key,
            "res.users",
            "read",
            [[self.user_a.id]],
            {"fields": ["login"]},
        )

    def _assert_key_refused(self, key):
        with mute_logger("odoo.http"), self.assertRaises(xmlrpc.client.Fault):
            self._read_login(key)

    def test_issue_key_belongs_to_device_user(self):
        key = self.device_a._issue_key()
        self.assertRegex(key, r"^[0-9a-f]{40}$")
        self.assertEqual(self.device_a.apikey_id.user_id, self.user_a)
        self.assertFalse(self.device_a.apikey_id.scope)
        self.assertEqual(
            self.device_a.apikey_id.expiration_date, self.device_a.key_expiry
        )
        expected = fields.Datetime.now() + timedelta(days=30)
        self.assertLess(abs(self.device_a.key_expiry - expected), timedelta(seconds=60))

    def test_issue_key_respects_group_duration(self):
        # The longest duration among the owner's groups bounds the key, even
        # under the module's own lifetime and its lower bound.
        self.env.ref("base.group_user").api_key_duration = 3
        self.device_a._issue_key()
        expected = fields.Datetime.now() + timedelta(days=3)
        self.assertLess(abs(self.device_a.key_expiry - expected), timedelta(seconds=60))
        self.assertEqual(
            self.device_a.apikey_id.expiration_date, self.device_a.key_expiry
        )

    def test_issue_key_all_group_durations_zero(self):
        # As in Odoo, groups whose durations are all 0 bound a key to 1 day.
        self.env["res.groups"].search([]).api_key_duration = 0
        self.device_a._issue_key()
        expected = fields.Datetime.now() + timedelta(days=1)
        self.assertLess(abs(self.device_a.key_expiry - expected), timedelta(seconds=60))

    def test_issue_key_admin_not_capped(self):
        self.env.ref("base.group_user").api_key_duration = 3
        device = self._device(self.admin)
        device._issue_key()
        expected = fields.Datetime.now() + timedelta(days=30)
        self.assertLess(abs(device.key_expiry - expected), timedelta(seconds=60))

    def test_issue_key_as_admin_targets_user(self):
        self.device_a.with_user(self.admin)._issue_key()
        self.assertEqual(self.device_a.apikey_id.user_id, self.user_a)

    def test_check_key(self):
        key = self.device_a._issue_key()
        self.assertTrue(self.device_a._check_key(key))
        self.assertFalse(self.device_a._check_key("0" * 40))
        other_key = self._device(self.user_a)._issue_key()
        self.assertFalse(self.device_a._check_key(other_key))
        self.env.cr.execute(
            "UPDATE res_users_apikeys SET expiration_date = %s WHERE id = %s",
            [
                fields.Datetime.now() - timedelta(minutes=1),
                self.device_a.apikey_id.id,
            ],
        )
        self.assertFalse(self.device_a._check_key(key))

    def test_check_key_without_key_row_hashes(self):
        # A device whose key expired or is gone hashes the key all the same,
        # as a device whose key is wrong does.
        key = self.device_a._issue_key()
        self.env.cr.execute(
            "UPDATE res_users_apikeys SET expiration_date = %s WHERE id = %s",
            [
                fields.Datetime.now() - timedelta(minutes=1),
                self.device_a.apikey_id.id,
            ],
        )
        module = "odoo.addons.erplibre_mobile_pairing.models.erplibre_mobile_device"
        with patch(f"{module}.KEY_CRYPT_CONTEXT", wraps=KEY_CRYPT_CONTEXT) as crypt:
            self.assertFalse(self.device_a._check_key(key))
            self.device_a._drop_key()
            self.assertFalse(self.device_a._check_key(key))
        self.assertEqual(crypt.verify.call_count, 2)

    def test_issue_key_replaces_previous(self):
        first = self.device_a._issue_key()
        first_row = self.device_a.apikey_id
        self.device_a._issue_key()
        self.assertFalse(first_row.exists())
        self.assertFalse(self.device_a._check_key(first))
        self.assertEqual(self.device_a.state, "active")

    def test_xmlrpc_key_refused_after_revoke(self):
        key = self.device_a._issue_key()
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        self.device_a._revoke()
        self._assert_key_refused(key)

    def test_xmlrpc_rotated_key_refused(self):
        key = self.device_a._issue_key()
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        new_key = self.device_a._issue_key()
        self._assert_key_refused(key)
        self.assertEqual(self._read_login(new_key)[0]["login"], "pair_a@example.org")

    def test_revoke(self):
        self.device_a._issue_key()
        key_row = self.device_a.apikey_id
        self.device_a._revoke()
        self.assertEqual(self.device_a.state, "revoked")
        self.assertTrue(self.device_a.revoked_at)
        self.assertFalse(key_row.exists())
        self.assertFalse(self.device_a.apikey_id)

    def test_native_key_delete_revokes_device(self):
        self.device_a._issue_key()
        self.device_a.apikey_id.with_user(self.user_a)._remove()
        self.assertEqual(self.device_a.state, "revoked")
        self.assertFalse(self.device_a.apikey_id)

    def test_context_flag_does_not_spare_device(self):
        # The module's own removals are marked where no RPC caller reaches:
        # a context key sent with the removal changes nothing.
        self.device_a._issue_key()
        self.device_a.apikey_id.with_user(self.admin).with_context(
            erplibre_mobile_pairing_key_rotation=True
        )._remove()
        self.assertEqual(self.device_a.state, "revoked")
        self.assertFalse(self.device_a.apikey_id)

    def test_core_gc_clears_key_cache(self):
        key = self.device_a._issue_key()
        # The first call puts the key in the cache of res.users.check.
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE res_users_apikeys SET expiration_date = %s WHERE id = %s",
            [fields.Datetime.now() - timedelta(minutes=1), self.device_a.apikey_id.id],
        )
        self.env["res.users.apikeys"]._gc_user_apikeys()
        self._assert_key_refused(key)

    def test_cron_clears_cache_of_deleted_key(self):
        # The key row is gone before the cron runs, deleted in SQL: the
        # device still points at it, and the cron clears the cache anyway.
        key = self.device_a._issue_key()
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        self.env.flush_all()
        self.env.cr.execute(
            "DELETE FROM res_users_apikeys WHERE id = %s",
            [self.device_a.apikey_id.id],
        )
        self.device_a.sudo().key_expiry = fields.Datetime.now() - timedelta(minutes=1)
        self.env["erplibre.mobile.device"]._cron_expire_keys()
        self.assertFalse(self.device_a.apikey_id)
        self._assert_key_refused(key)

    def test_totp_device_unlink_leaves_devices(self):
        key = self.device_a._issue_key()
        shared_id = self.device_a.apikey_id.id
        # A trusted browser row whose id equals the device key's id: both
        # models draw ids from their own sequence, so the ids can collide.
        self.env.cr.execute(
            """
            INSERT INTO auth_totp_device (id, name, user_id, index, key)
            VALUES (%s, 'Example browser', %s, 'abcd1234', 'example-hash')
            """,
            [shared_id, self.user_a.id],
        )
        self.env["auth_totp.device"].browse(shared_id).sudo().unlink()
        self.assertEqual(self.device_a.state, "active")
        self.assertTrue(self.device_a._check_key(key))

    def test_cron_expire_keys(self):
        key = self.device_a._issue_key()
        key_row = self.device_a.apikey_id
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        past = fields.Datetime.now() - timedelta(minutes=1)
        self.device_a.sudo().key_expiry = past
        self.env.cr.execute(
            "UPDATE res_users_apikeys SET expiration_date = %s WHERE id = %s",
            [past, key_row.id],
        )
        self.env["erplibre.mobile.device"]._cron_expire_keys()
        self.assertFalse(key_row.exists())
        self.assertFalse(self.device_a.apikey_id)
        self.assertEqual(self.device_a.state, "active")
        self._assert_key_refused(key)

    def test_unlink_drops_key(self):
        key = self.device_a._issue_key()
        key_row = self.device_a.apikey_id
        self.assertEqual(self._read_login(key)[0]["login"], "pair_a@example.org")
        self.device_a.with_user(self.admin).unlink()
        self.assertFalse(key_row.exists())
        self._assert_key_refused(key)

    def test_uninstall_hook_drops_keys(self):
        device_b = self._device(self.user_b)
        key_a = self.device_a._issue_key()
        key_b = device_b._issue_key()
        self.assertEqual(self._read_login(key_a)[0]["login"], "pair_a@example.org")
        rows = self.device_a.apikey_id | device_b.sudo().apikey_id
        uninstall_hook(self.env)
        self.assertFalse(rows.exists())
        self._assert_key_refused(key_a)
        self.assertFalse(device_b._check_key(key_b))

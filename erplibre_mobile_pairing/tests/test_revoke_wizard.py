# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from ..const import ICP_PREFIX
from .common import IdentityCheckedMixin, PairingCommon


@tagged("post_install", "-at_install")
class TestRevokeWizard(IdentityCheckedMixin, PairingCommon):
    def _wizard(self, device, user, **vals):
        """Open the revoke dialog of ``device`` as ``user`` and return it."""
        action = device.with_user(user).action_open_revoke_wizard()
        return (
            self.env["erplibre.mobile.device.revoke.wizard"]
            .with_user(user)
            .with_context(**action["context"])
            .create(vals)
        )

    def _set_offer(self, value):
        self.env["ir.config_parameter"].sudo().set_param(
            ICP_PREFIX + "revoke_offers_password_reset", value
        )

    def test_owner_revokes(self):
        device = self._device(self.user_a)
        self._wizard(device, self.user_a).action_confirm()
        self.assertEqual(device.state, "revoked")

    def test_other_user_cannot_revoke(self):
        device = self._device(self.user_a)
        with self.assertRaises(AccessError):
            device.with_user(self.user_b).action_open_revoke_wizard()
        Wizard = self.env["erplibre.mobile.device.revoke.wizard"]
        # Over RPC, a dialog of user_b cannot point at user_a's device.
        with self.assertRaises(AccessError):
            Wizard.with_user(self.user_b).create({"device_id": device.id})
        with self.assertRaises(AccessError):
            Wizard.with_user(self.user_b).with_context(
                default_device_id=device.id
            ).create({})
        own = self._wizard(self._device(self.user_b), self.user_b)
        with self.assertRaises(AccessError):
            own.write({"device_id": device.id})
        wizard = Wizard.create({"device_id": device.id})
        with self.assertRaises(AccessError):
            wizard.with_user(self.user_b).action_confirm()
        self.assertEqual(device.state, "active")

    def test_confirm_checks_identity(self):
        method = type(self.env["erplibre.mobile.device.revoke.wizard"]).action_confirm
        self.assertTrue(getattr(method, "__has_check_identity", False))
        device = self._device(self.user_a)
        wizard = self._wizard(device, self.user_a)
        del self.session["identity-check-last"]
        action = wizard.action_confirm()
        self.assertEqual(action["res_model"], "res.users.identitycheck")
        self.assertEqual(device.state, "active")

    def test_admin_revokes_any(self):
        device = self._device(self.user_a)
        self._wizard(device, self.admin).action_confirm()
        self.assertEqual(device.state, "revoked")

    def test_admin_revoke_blocks_hardware(self):
        device = self._device(self.user_a)
        self._wizard(device, self.admin).action_confirm()
        self.assertTrue(device.sudo().hardware_blocked)

    def test_owner_revoke_does_not_block_hardware(self):
        # The owner revoking a phone may pair it again; so may an owner who
        # sent another user's phone identifier on purpose.
        device = self._device(self.user_a)
        self._wizard(device, self.user_a).action_confirm()
        self.assertEqual(device.state, "revoked")
        self.assertFalse(device.sudo().hardware_blocked)

    def test_owner_revoke_keeps_admin_block(self):
        # A block set by an administrator outlives any later revocation
        # without one, such as the revocation of a departed user's devices.
        device = self._device(self.user_a)
        self._wizard(device, self.admin).action_confirm()
        device.sudo()._revoke()
        self.assertTrue(device.sudo().hardware_blocked)

    def test_revoked_device_refused(self):
        # A revoked device is not revoked again, even over RPC where the
        # button is not shown: it keeps what its revocation recorded.
        device = self._device(self.user_a)
        self._wizard(device, self.admin).action_confirm()
        revoked_at = device.sudo().revoked_at
        with self.assertRaises(UserError):
            device.with_user(self.user_a).action_open_revoke_wizard()
        Wizard = self.env["erplibre.mobile.device.revoke.wizard"].with_user(self.user_a)
        with self.assertRaises(UserError):
            Wizard.create({"device_id": device.id})
        self.assertEqual(device.sudo().revoked_at, revoked_at)

    def test_reset_offer_follows_setting(self):
        device = self._device(self.user_a)
        self.assertFalse(self._wizard(device, self.user_a).offer_password_reset)
        self._set_offer("True")
        self.assertTrue(self._wizard(device, self.user_a).offer_password_reset)

    def _paired(self, user):
        """Return an active device of ``user`` paired as the routes pair."""
        device, __ = self.env["erplibre.mobile.device"]._pair(user, {})
        return device

    def test_reset_shows_recipient(self):
        self._set_offer("True")
        wizard = self._wizard(self._paired(self.user_a), self.user_a)
        self.assertEqual(wizard.reset_email, "pair_a@example.org")
        self.assertFalse(wizard.reset_email_changed)

    def test_reset_refused_when_email_changed_since_pairing(self):
        # The address was rewritten after pairing, as a holder of the device
        # key may do over RPC: the reset mail would go to that address.
        self._set_offer("True")
        device = self._paired(self.user_a)
        self.user_a.sudo().email = "changed@example.org"
        wizard = self._wizard(device, self.user_a, reset_password=True)
        self.assertEqual(wizard.reset_email, "changed@example.org")
        self.assertTrue(wizard.reset_email_changed)
        with patch.object(
            type(self.env["res.users"]), "action_reset_password"
        ) as reset:
            action = wizard.action_confirm()
        reset.assert_not_called()
        self.assertEqual(device.state, "revoked")
        self.assertEqual(action["tag"], "display_notification")
        self.assertEqual(action["params"]["type"], "warning")

    def test_reset_password_called(self):
        self._set_offer("True")
        device = self._paired(self.user_a)
        wizard = self._wizard(device, self.user_a, reset_password=True)
        with patch.object(
            type(self.env["res.users"]), "action_reset_password", autospec=True
        ) as reset:
            wizard.action_confirm()
        reset.assert_called_once()
        self.assertEqual(reset.call_args.args[0], self.user_a)
        self.assertEqual(device.state, "revoked")

    def test_reset_failure_keeps_revocation(self):
        self._set_offer("True")
        user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Pair No Mail",
                    "login": "pair_nomail@example.org",
                    "groups_id": [(6, 0, [self.env.ref("base.group_user").id])],
                }
            )
        )
        self.assertFalse(user.email)
        device = self._paired(user)
        key = device._issue_key()
        key_row = device.sudo().apikey_id
        wizard = self._wizard(device, self.admin, reset_password=True)
        action = wizard.action_confirm()
        self.assertEqual(action["tag"], "display_notification")
        self.assertEqual(action["params"]["type"], "warning")
        self.assertEqual(device.state, "revoked")
        self.assertFalse(key_row.exists())
        self.assertFalse(device._check_key(key))

    def test_reset_ignored_when_setting_off(self):
        device = self._device(self.user_a)
        wizard = self._wizard(device, self.user_a, reset_password=True)
        with patch.object(
            type(self.env["res.users"]), "action_reset_password"
        ) as reset:
            wizard.action_confirm()
        reset.assert_not_called()
        self.assertEqual(device.state, "revoked")

    def test_profile_reads_devices(self):
        device_a = self._device(self.user_a)
        self._device(self.user_b)
        data = self.user_a.with_user(self.user_a).read(["erplibre_mobile_device_ids"])
        self.assertEqual(data[0]["erplibre_mobile_device_ids"], device_a.ids)

    def test_gc_pending_devices(self):
        now = fields.Datetime.now()
        old = self._device(
            self.user_a, "pending", code_deadline=now - timedelta(days=2)
        )
        recent = self._device(
            self.user_a, "pending", code_deadline=now - timedelta(hours=1)
        )
        stale_active = self._device(
            self.user_a, "active", code_deadline=now - timedelta(days=2)
        )
        self.env["erplibre.mobile.device"]._gc_pending_devices()
        self.assertFalse(old.exists())
        self.assertTrue(recent.exists())
        self.assertTrue(stale_active.exists())

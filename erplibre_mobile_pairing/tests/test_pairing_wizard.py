# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
from datetime import datetime, timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..tools import build_pairing_uri, hash_secret, new_code, new_topic, to_iso
from .common import IdentityCheckedMixin, PairingCommon


@tagged("post_install", "-at_install")
class TestPairingTools(TransactionCase):
    def test_build_pairing_uri(self):
        self.assertEqual(
            build_pairing_uri(
                "https://odoo.example.org",
                "demo_db",
                "C" * 32,
                datetime(2026, 12, 4, 12, 0, 0),
            ),
            "erplibre://pair?v=1&url=https%3A%2F%2Fodoo.example.org&db=demo_db"
            "&code=" + "C" * 32 + "&exp=1796385600",
        )

    def test_new_code_and_topic(self):
        self.assertRegex(new_code(), r"^[A-Za-z0-9_-]{32}$")
        self.assertNotEqual(new_code(), new_code())
        self.assertRegex(new_topic("erplibre-"), r"^erplibre-[A-Za-z0-9_-]{22}$")

    def test_to_iso(self):
        self.assertEqual(
            to_iso(datetime(2026, 12, 4, 12, 0, 0)), "2026-12-04T12:00:00Z"
        )
        self.assertIsNone(to_iso(False))


@tagged("post_install", "-at_install")
class TestPairingWizard(IdentityCheckedMixin, PairingCommon):
    def _open_wizard(self, target, as_user):
        """Open the pairing dialog of ``target`` as ``as_user``; return it."""
        action = target.with_user(as_user)._erplibre_mobile_open_pairing_wizard()
        self.assertEqual(action["target"], "new")
        return self.env[action["res_model"]].with_user(as_user).browse(action["res_id"])

    def _devices_of(self, user):
        return (
            self.env["erplibre.mobile.device"]
            .sudo()
            .search([("user_id", "=", user.id)])
        )

    def test_create_pending(self):
        Device = self.env["erplibre.mobile.device"]
        device, code = Device._create_pending(self.user_a)
        self.assertEqual(device.state, "pending")
        self.assertEqual(device.user_id, self.user_a)
        self.assertEqual(device.name, "Mobile device")
        self.assertFalse(device.name_from_odoo)
        values = device.sudo().read()[0]
        self.assertEqual(values["code_hash"], hash_secret(code))
        for key, value in values.items():
            self.assertNotIn(code, str(value), key)
        expected = fields.Datetime.now() + timedelta(minutes=10)
        self.assertLess(abs(device.code_deadline - expected), timedelta(seconds=60))
        named, _code = Device._create_pending(self.user_a, "Example phone")
        self.assertEqual(named.name, "Example phone")
        self.assertTrue(named.name_from_odoo)

    def test_consume_code_single_use(self):
        Device = self.env["erplibre.mobile.device"]
        device, code = Device._create_pending(self.user_a)
        self.assertEqual(Device._consume_code(code), device)
        self.assertFalse(device.sudo().code_hash)
        self.assertFalse(Device._consume_code(code))

    def test_consume_code_expired(self):
        Device = self.env["erplibre.mobile.device"]
        device, code = Device._create_pending(self.user_a)
        device.sudo().code_deadline = fields.Datetime.now() - timedelta(minutes=1)
        self.assertFalse(Device._consume_code(code))

    def test_consume_code_unknown(self):
        Device = self.env["erplibre.mobile.device"]
        Device._create_pending(self.user_a)
        self.assertFalse(Device._consume_code(new_code()))

    def test_user_pairs_self(self):
        wizard = self._open_wizard(self.user_a, self.user_a)
        self.assertEqual(wizard.state, "name")
        wizard.device_name = "Example phone"
        action = wizard.action_show_qr()
        self.assertEqual(
            (action["res_model"], action["res_id"]), (wizard._name, wizard.id)
        )
        self.assertEqual(wizard.state, "qr")
        self.assertEqual(base64.b64decode(wizard.qr_image)[:8], b"\x89PNG\r\n\x1a\n")
        device = self._devices_of(self.user_a)
        self.assertEqual(len(device), 1)
        self.assertEqual(device.state, "pending")
        self.assertEqual(device.name, "Example phone")
        self.assertTrue(device.name_from_odoo)
        self.assertEqual(wizard.device_id, device)
        self.assertEqual(wizard.code_deadline, device.code_deadline)

    def test_user_cannot_pair_other(self):
        with self.assertRaises(AccessError):
            self.user_b.with_user(self.user_a)._erplibre_mobile_open_pairing_wizard()

    def test_wizard_rpc_other_user_refused(self):
        wizard = (
            self.env["erplibre.mobile.pairing.wizard"]
            .with_user(self.user_a)
            .create({"user_id": self.user_b.id})
        )
        with self.assertRaises(AccessError):
            wizard.action_show_qr()
        self.assertFalse(self._devices_of(self.user_b))

    def test_admin_pairs_other(self):
        wizard = self._open_wizard(self.user_b, self.admin)
        wizard.action_show_qr()
        self.assertEqual(wizard.state, "qr")
        device = self._devices_of(self.user_b)
        self.assertEqual(len(device), 1)
        self.assertEqual(device.state, "pending")
        self.assertEqual(wizard.device_id, device)

    def test_share_user_refused(self):
        archived = self.user_b.copy({"login": "pair_archived@example.org"})
        archived.active = False
        cases = [
            (self.user_portal, self.admin),
            (self.user_portal, self.user_portal),
            (archived, self.admin),
        ]
        for target, as_user in cases:
            with self.subTest(target=target.login, as_user=as_user.login):
                with self.assertRaises(UserError) as caught:
                    target.with_user(as_user)._erplibre_mobile_open_pairing_wizard()
                self.assertNotIsInstance(caught.exception, AccessError)

    def test_pair_action_checks_identity(self):
        self.assertTrue(
            getattr(
                type(self.env["res.users"]).action_erplibre_mobile_pair,
                "__has_check_identity",
                False,
            )
        )

    def test_show_qr_checks_identity(self):
        method = type(self.env["erplibre.mobile.pairing.wizard"]).action_show_qr
        self.assertTrue(getattr(method, "__has_check_identity", False))
        wizard = self._open_wizard(self.user_a, self.user_a)
        del self.session["identity-check-last"]
        action = wizard.action_show_qr()
        self.assertEqual(action["res_model"], "res.users.identitycheck")
        self.assertEqual(wizard.state, "name")
        self.assertFalse(wizard.qr_image)
        self.assertFalse(self._devices_of(self.user_a))

    def test_show_qr_issues_one_code(self):
        wizard = self._open_wizard(self.user_a, self.user_a)
        wizard.action_show_qr()
        image = wizard.qr_image
        action = wizard.action_show_qr()
        self.assertEqual(action["res_id"], wizard.id)
        self.assertEqual(wizard.qr_image, image)
        self.assertEqual(len(self._devices_of(self.user_a)), 1)

    def test_wizard_fields_set_by_actions_only(self):
        device_b = self._device(
            self.user_b,
            "pending",
            name="Example tablet",
            code_deadline=fields.Datetime.now() + timedelta(minutes=10),
        )
        wizard = self._open_wizard(self.user_a, self.user_a)
        png = base64.b64encode(b"\x89PNG\r\n\x1a\n")
        for vals in (
            {"device_id": device_b.id},
            {"user_id": self.user_b.id},
            {"qr_image": png},
        ):
            with self.subTest(vals=list(vals)), self.assertRaises(AccessError):
                wizard.write(vals)
        Wizard = self.env["erplibre.mobile.pairing.wizard"].with_user(self.user_a)
        with self.assertRaises(AccessError):
            Wizard.create({"user_id": self.user_a.id, "device_id": device_b.id})
        with self.assertRaises(AccessError):
            Wizard.with_context(default_device_id=device_b.id).create(
                {"user_id": self.user_a.id}
            )
        self.assertFalse(wizard.device_id)
        self.assertFalse(wizard.code_deadline)

    def test_wizard_hidden_from_other_users(self):
        wizard = self._open_wizard(self.user_a, self.user_a)
        wizard.action_show_qr()
        self.assertTrue(wizard.qr_image)
        Wizard = self.env["erplibre.mobile.pairing.wizard"]
        for other in (self.user_b, self.admin):
            with self.subTest(user=other.login):
                self.assertFalse(Wizard.with_user(other).search([]))
                foreign = Wizard.with_user(other).browse(wizard.id)
                with self.assertRaises(AccessError):
                    foreign.read(["qr_image"])
                with self.assertRaises(AccessError):
                    foreign.write({"device_name": "Example tablet"})
        self.assertEqual(wizard.read(["qr_image"])[0]["qr_image"], wizard.qr_image)

    def test_done_clears_qr(self):
        wizard = self._open_wizard(self.user_a, self.user_a)
        wizard.action_show_qr()
        self.assertTrue(wizard.qr_image)
        action = wizard.action_done()
        self.assertEqual(action, {"type": "ir.actions.act_window_close"})
        self.assertFalse(wizard.qr_image)

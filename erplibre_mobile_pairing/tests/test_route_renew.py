# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
import time
import uuid
from datetime import timedelta

from odoo import fields
from odoo.tests import tagged

from odoo.addons.auth_totp.models.totp import hotp

from .common import PairingHttpCase

RENEW = "/erplibre_mobile/pair/renew"
PASSWORD_A = "Pair-A-example-1"
TOTP_SECRET = base64.b32encode(b"renewal-example-key!").decode()


@tagged("post_install", "-at_install")
class TestRouteRenew(PairingHttpCase):
    def setUp(self):
        super().setUp()
        self.device, self.key = self.env["erplibre.mobile.device"]._pair(
            self.user_a, {}
        )
        self.uuid = self.device.device_uuid

    def _renew(self, **values):
        """POST a renewal of ``self.device`` on the test database."""
        payload = {"db": self.env.cr.dbname, "device_uuid": self.uuid}
        payload.update(values)
        return self._post(RENEW, payload)

    def _renew_password(self, login="pair_a@example.org", password=PASSWORD_A, **kw):
        return self._renew(login=login, password=password, **kw)

    def _assert_error(self, res, status, error):
        """Check the status, the error code and the error body's base keys."""
        body = res.json()
        self.assertEqual(res.status_code, status)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertIs(body["ok"], False)
        self.assertEqual(body["error"], error)
        self.assertIsInstance(body["message"], str)
        return body

    def _expire_key(self):
        """Move the expiry of the device's key row one minute into the past."""
        past = fields.Datetime.now() - timedelta(minutes=1)
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE res_users_apikeys SET expiration_date = %s WHERE id = %s",
            [past, self.device.sudo().apikey_id.id],
        )
        self.device.sudo().key_expiry = past

    def _totp_code(self):
        """Return the current TOTP code of ``TOTP_SECRET``."""
        counter = int(time.time() // 30)
        return str(hotp(base64.b32decode(TOTP_SECRET), counter)).zfill(6)

    def test_renew_with_key(self):
        confirmed_before = self.device.confirmed_at
        with self.assertLogs("odoo", level="DEBUG") as logs:
            res = self._renew(key=self.key, phone_model="Pixel 9", app_version="1.2.3")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        body = res.json()
        self.assertIs(body["ok"], True)
        self.assertEqual(
            set(body["credentials"]), {"uid", "key", "key_expiry", "reconfirm_deadline"}
        )
        self.assertEqual(body["credentials"]["uid"], self.user_a.id)
        new = body["credentials"]["key"]
        output = "\n".join(logs.output)
        self.assertNotIn(self.key, output)
        self.assertNotIn(new, output)
        # The device UUID renews the key: the log names the device by id.
        # SQL tracing prints the device row itself; every other logger is
        # checked.
        messages = "\n".join(
            record.getMessage()
            for record in logs.records
            if record.name != "odoo.sql_db"
        )
        self.assertNotIn(self.uuid, messages)
        self.assertNotEqual(new, self.key)
        self.assertFalse(self.device._check_key(self.key))
        self.assertTrue(self.device._check_key(new))
        # Key mode does not reset the re-confirmation period.
        self.assertEqual(self.device.confirmed_at, confirmed_before)
        device = self.device.sudo()
        self.assertEqual((device.phone_model, device.app_version), ("Pixel 9", "1.2.3"))

    def test_renew_reconfirm_required(self):
        confirmed = fields.Datetime.now() - timedelta(days=91)
        self.device.sudo().confirmed_at = confirmed
        body = self._assert_error(self._renew(key=self.key), 403, "reconfirm_required")
        self.assertEqual(
            body["reconfirm_deadline"],
            (confirmed + timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        res = self._renew_password()
        self.assertEqual(res.status_code, 200)
        # Password mode resets the re-confirmation period.
        delta = fields.Datetime.now() - self.device.sudo().confirmed_at
        self.assertLessEqual(abs(delta.total_seconds()), 60)
        self.assertTrue(self.device._check_key(res.json()["credentials"]["key"]))

    def test_renew_old_key_refused(self):
        res = self._renew(key=self.key)
        self.assertEqual(res.status_code, 200)
        self._assert_error(self._renew(key=self.key), 401, "key_invalid")

    def test_renew_expired_key(self):
        self._expire_key()
        self._assert_error(self._renew(key=self.key), 401, "key_invalid")

    def test_renew_keeps_pairing_email(self):
        # The address of the pairing is the one a revocation may send a reset
        # mail to. A holder of the key may rewrite the address, then have
        # the key replaced, after which the app renews by password on its
        # own: no renewal records the new address.
        device = self.device.sudo()
        paired = device.email_hash
        self.user_a.sudo().email = "renewed@example.org"
        self.assertEqual(self._renew(key=self.key).status_code, 200)
        self.assertEqual(self._renew_password().status_code, 200)
        self.assertEqual(device.email_hash, paired)
        self.assertNotEqual(device.email_hash, device._owner_email_hash())

    def test_renew_password_after_expiry(self):
        self._expire_key()
        res = self._renew_password()
        self.assertEqual(res.status_code, 200)
        self.assertTrue(self.device._check_key(res.json()["credentials"]["key"]))

    def test_renew_password_other_user(self):
        self._assert_error(
            self._renew_password(
                login="pair_b@example.org", password="Pair-B-example-2"
            ),
            401,
            "credentials_invalid",
        )
        self.assertTrue(self.device._check_key(self.key))

    def test_renew_revoked(self):
        self.device._revoke()
        # Key mode tells nothing more than a wrong key; the password does.
        self._assert_error(self._renew(key=self.key), 401, "key_invalid")
        self._assert_error(self._renew_password(), 403, "device_revoked")
        self.assertFalse(self.device.sudo().apikey_id)

    def test_renew_key_mode_reveals_nothing_before_key(self):
        wrong = "0" * 40
        unknown = self._renew(device_uuid=str(uuid.uuid4()), key=wrong)
        self._assert_error(unknown, 401, "key_invalid")
        self.device.sudo().confirmed_at = fields.Datetime.now() - timedelta(days=91)
        late = self._assert_error(self._renew(key=wrong), 401, "key_invalid")
        self.assertNotIn("reconfirm_deadline", late)
        self.device._revoke()
        self._assert_error(self._renew(key=wrong), 401, "key_invalid")

    def test_renew_user_no_longer_internal(self):
        portal = self.env.ref("base.group_portal")
        self.user_a.sudo().groups_id = [(6, 0, [portal.id])]
        self._assert_error(self._renew(key=self.key), 401, "key_invalid")
        self._assert_error(self._renew_password(), 403, "device_revoked")

    def test_renew_archived_user(self):
        self.user_a.sudo().active = False
        self._assert_error(self._renew(key=self.key), 401, "key_invalid")

    def test_renew_unknown_device(self):
        unknown = str(uuid.uuid4())
        self._assert_error(
            self._renew(device_uuid=unknown, key=self.key), 401, "key_invalid"
        )
        self._assert_error(
            self._renew_password(device_uuid=unknown), 404, "device_unknown"
        )

    def test_renew_totp(self):
        self.user_a.sudo().totp_secret = TOTP_SECRET
        body = self._assert_error(self._renew_password(), 401, "totp_required")
        self.assertEqual(body["mfa_type"], "totp")
        res = self._renew_password(totp_code=self._totp_code())
        self.assertEqual(res.status_code, 200)

    def test_totp_failures_count_per_user(self):
        self.user_a.sudo().totp_secret = TOTP_SECRET
        valid = {
            str(
                hotp(base64.b32decode(TOTP_SECRET), int(time.time() // 30) + step)
            ).zfill(6)
            for step in range(-2, 3)
        }
        wrong = next(
            code for code in ("000000", "111111", "222222") if code not in valid
        )
        for __ in range(5):
            self._assert_error(
                self._renew_password(totp_code=wrong), 401, "totp_invalid"
            )
        # The budget belongs to the user: the login route refuses even the
        # right code, before examining it.
        res = self._post(
            "/erplibre_mobile/pair/login",
            {
                "db": self.env.cr.dbname,
                "login": "pair_a@example.org",
                "password": PASSWORD_A,
                "totp_code": self._totp_code(),
            },
        )
        self._assert_error(res, 429, "rate_limited")
        # Another device of the same user has no budget of 2FA guesses of
        # its own.
        other, other_key = self.env["erplibre.mobile.device"]._pair(self.user_a, {})
        res = self._post(
            RENEW,
            {
                "db": self.env.cr.dbname,
                "device_uuid": other.device_uuid,
                "login": "pair_a@example.org",
                "password": PASSWORD_A,
                "totp_code": self._totp_code(),
            },
        )
        self._assert_error(res, 429, "rate_limited")
        self.assertTrue(other._check_key(other_key))

    def test_renew_bad_request(self):
        self._assert_error(self._renew(), 400, "bad_request")
        body = self._assert_error(
            self._renew(device_uuid="not-a-uuid", key=self.key), 400, "bad_request"
        )
        self.assertEqual(body["field"], "device_uuid")
        self.assertTrue(self.device._check_key(self.key))

    def test_renew_key_failures_count_per_address_only(self):
        # A key cannot be guessed: a wrong one counts against the address
        # only, and whoever knows the UUID cannot lock the device out.
        wrong = "0" * 40
        for __ in range(5):
            self._assert_error(self._renew(key=wrong), 401, "key_invalid")
        attempts = self.env["erplibre.mobile.pairing.attempt"].sudo().search([])
        self.assertEqual(set(attempts.mapped("subject")), {False})
        res = self._renew(key=self.key)
        self.assertEqual(res.status_code, 200)
        # The address limit still holds.
        for __ in range(10):
            self._renew(key=wrong)
        res = self._renew(key=res.json()["credentials"]["key"])
        body = self._assert_error(res, 429, "rate_limited")
        self.assertEqual(res.headers["Retry-After"], str(body["retry_after"]))

    def test_renew_password_failures_count_per_login(self):
        # Password mode counts its failures under the login, as the login
        # route does: a renewal cannot try passwords outside that budget.
        for __ in range(5):
            self._assert_error(
                self._renew_password(password="wrong-example"),
                401,
                "credentials_invalid",
            )
        res = self._post(
            "/erplibre_mobile/pair/login",
            {
                "db": self.env.cr.dbname,
                "login": "pair_a@example.org",
                "password": PASSWORD_A,
            },
        )
        self._assert_error(res, 429, "rate_limited")

    def test_ping_updates_activity(self):
        before = fields.Datetime.now() - timedelta(days=1)
        self.device.sudo().last_activity = before
        result = (
            self.env["erplibre.mobile.device"]
            .with_user(self.user_a)
            .mobile_ping(self.uuid, app_version="1.2.4")
        )
        device = self.device.sudo()
        self.assertEqual(
            result,
            {
                "state": "active",
                "key_expiry": device.key_expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "reconfirm_deadline": device.reconfirm_deadline.strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
                "sync": {"auto_sync": True, "poll_interval_minutes": 5},
            },
        )
        self.assertEqual(device.app_version, "1.2.4")
        self.assertGreater(device.last_activity, before)

    def test_ping_sends_sync_settings(self):
        # The ping carries the settings as stored now, so a phone that follows
        # Odoo learns a change at its next sync; a stored interval outside
        # the selection is sent as the default.
        Device = self.env["erplibre.mobile.device"].with_user(self.user_a)
        self.env["res.config.settings"].create(
            {
                "erplibre_mobile_auto_sync": False,
                "erplibre_mobile_poll_interval": "15",
            }
        ).execute()
        self.assertEqual(
            Device.mobile_ping(self.uuid)["sync"],
            {"auto_sync": False, "poll_interval_minutes": 15},
        )
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.poll_interval_minutes", "7"
        )
        self.assertEqual(
            Device.mobile_ping(self.uuid)["sync"],
            {"auto_sync": False, "poll_interval_minutes": 5},
        )

    def test_ping_other_user(self):
        before = fields.Datetime.now() - timedelta(days=1)
        self.device.sudo().last_activity = before
        Device = self.env["erplibre.mobile.device"]
        self.assertEqual(
            Device.with_user(self.user_b).mobile_ping(self.uuid, app_version="9.9.9"),
            {"state": "unknown"},
        )
        self.assertEqual(
            Device.with_user(self.user_a).mobile_ping({"uuid": self.uuid}),
            {"state": "unknown"},
        )
        device = self.device.sudo()
        self.assertEqual(device.last_activity, before)
        self.assertNotEqual(device.app_version, "9.9.9")

    def test_ping_over_xmlrpc_with_key(self):
        result = self.xmlrpc_object.execute_kw(
            self.env.cr.dbname,
            self.user_a.id,
            self.key,
            "erplibre.mobile.device",
            "mobile_ping",
            [self.uuid],
            {"app_version": "1.2.5"},
        )
        self.assertEqual(result["state"], "active")
        self.assertEqual(self.device.sudo().app_version, "1.2.5")

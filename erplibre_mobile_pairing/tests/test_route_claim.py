# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
from datetime import timedelta

from odoo import fields
from odoo.tests import tagged

from ..const import ICP_PREFIX
from ..tools import hash_secret
from .common import PairingHttpCase

INFO = "/erplibre_mobile/pair/info"
CLAIM = "/erplibre_mobile/pair/claim"


@tagged("post_install", "-at_install")
class TestRouteClaim(PairingHttpCase):
    def _devices_of(self, user):
        return (
            self.env["erplibre.mobile.device"]
            .sudo()
            .search([("user_id", "=", user.id)])
        )

    def _claim(self, code, **values):
        """POST a claim of ``code`` on the test database; return the response."""
        payload = {"db": self.env.cr.dbname, "code": code}
        payload.update(values)
        return self._post(CLAIM, payload)

    def _assert_error(self, res, status, error):
        """Check the status, the error code and the error body's base keys."""
        body = res.json()
        self.assertEqual(res.status_code, status)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertIs(body["ok"], False)
        self.assertEqual(body["error"], error)
        self.assertIsInstance(body["message"], str)
        return body

    def test_info(self):
        res = self.url_open(INFO)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        # Without a db to compare, the database name is not announced.
        self.assertEqual(
            res.json(),
            {
                "ok": True,
                "module": "erplibre_mobile_pairing",
                "api_version": 1,
                "odoo_version": "18.0",
                "features": {"qr": True, "login": True, "totp_mail": False},
                "key_lifetime_days": 30,
                "reconfirm_days": 90,
            },
        )
        res = self.url_open(INFO + "?db=" + self.env.cr.dbname)
        self.assertEqual(res.json()["database"], self.env.cr.dbname)

    def test_info_db_mismatch(self):
        res = self.url_open(INFO + "?db=other_demo_db")
        body = self._assert_error(res, 409, "database_mismatch")
        self.assertNotIn("database", body)
        self.assertNotIn(self.env.cr.dbname, res.text)
        res = self.url_open(INFO + "?db=" + self.env.cr.dbname)
        self.assertEqual(res.status_code, 200)
        # The claim checks its db the same way, before spending the code.
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        body = self._assert_error(
            self._post(CLAIM, {"db": "other_demo_db", "code": code}),
            409,
            "database_mismatch",
        )
        self.assertNotIn("database", body)
        self.assertEqual(self._claim(code).status_code, 200)

    def test_claim_refuses_non_json_content_type(self):
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        payload = {"db": self.env.cr.dbname, "code": code}
        # A browser sends text/plain cross-site without a preflight.
        res = self.opener.post(
            self.base_url() + CLAIM,
            data=json.dumps(payload),
            headers={"Content-Type": "text/plain"},
            timeout=12,
        )
        body = self._assert_error(res, 400, "bad_request")
        self.assertEqual(body["field"], "content_type")
        # The code is left unspent.
        self.assertEqual(self._claim(code).status_code, 200)

    def test_claim_sends_subscribe_token_only(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param(ICP_PREFIX + "ntfy_publish_token", "tk_publish_example")
        params.set_param(ICP_PREFIX + "ntfy_subscribe_token", "tk_read_example")
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        res = self._claim(code)
        self.assertEqual(res.json()["application"]["ntfy_token"], "tk_read_example")
        self.assertNotIn("tk_publish_example", res.text)

    def test_claim_success(self):
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        res = self._claim(
            code,
            device_name="Pixel test",
            phone_model="Pixel 9",
            app_version="1.2.3",
            hardware_id="hw-example-1",
        )
        body = res.json()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertIs(body["ok"], True)
        self.assertEqual(
            set(body["application"]),
            {
                "url",
                "database",
                "username",
                "odoo_version",
                "device_uuid",
                "device_name",
                "auto_sync",
                "poll_interval_minutes",
                "ntfy_url",
                "ntfy_topic",
                "ntfy_token",
            },
        )
        self.assertEqual(
            set(body["credentials"]),
            {"uid", "key", "key_expiry", "reconfirm_deadline"},
        )
        application, credentials = body["application"], body["credentials"]
        self.assertEqual(credentials["uid"], self.user_a.id)
        self.assertEqual(application["device_name"], "Pixel test")
        self.assertEqual(application["username"], "pair_a@example.org")
        self.assertEqual(application["database"], self.env.cr.dbname)
        self.assertEqual(application["device_uuid"], device.device_uuid)
        self.assertIs(application["auto_sync"], True)
        self.assertEqual(application["poll_interval_minutes"], 5)
        self.assertRegex(application["ntfy_topic"], r"^erplibre-[A-Za-z0-9_-]{22}$")
        self.assertRegex(credentials["key"], r"^[0-9a-f]{40}$")
        self.assertRegex(
            credentials["key_expiry"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$"
        )
        device = device.sudo()
        self.assertEqual(device.state, "active")
        self.assertEqual(device.phone_model, "Pixel 9")
        self.assertEqual(device.app_version, "1.2.3")
        self.assertEqual(device.ntfy_topic, application["ntfy_topic"])
        self.assertEqual(device.hardware_hash, hash_secret("hw-example-1"))
        self.assertTrue(device.paired_at and device.confirmed_at)
        self.assertTrue(device._check_key(credentials["key"]))
        # Generated as the target user, not as the route's superuser.
        self.assertEqual(device.apikey_id.user_id, self.user_a)

    def test_claim_name_from_odoo_wins(self):
        Device = self.env["erplibre.mobile.device"]
        device, code = Device._create_pending(self.user_a, name="Office phone")
        res = self._claim(code, device_name="Pixel test", phone_model="Pixel 9")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["application"]["device_name"], "Office phone")
        # Without a name typed in Odoo: device_name, then phone_model.
        device, code = Device._create_pending(self.user_a)
        res = self._claim(code, phone_model="Pixel 9")
        self.assertEqual(res.json()["application"]["device_name"], "Pixel 9")

    def test_claim_code_reuse(self):
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        self.assertEqual(self._claim(code).status_code, 200)
        self._assert_error(self._claim(code), 401, "code_invalid")

    def test_claim_expired(self):
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        device.sudo().code_deadline = fields.Datetime.now() - timedelta(minutes=1)
        self._assert_error(self._claim(code), 401, "code_invalid")
        self.assertEqual(device.sudo().state, "pending")

    def test_claim_bad_request(self):
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        body = self._assert_error(
            self._post_raw(CLAIM, b"not json"), 400, "bad_request"
        )
        self.assertEqual(body["field"], "body")
        body = self._assert_error(self._post_raw(CLAIM, b"[1]"), 400, "bad_request")
        self.assertEqual(body["field"], "body")
        body = self._assert_error(
            self._post(CLAIM, {"db": self.env.cr.dbname}), 400, "bad_request"
        )
        self.assertEqual(body["field"], "code")
        body = self._assert_error(self._claim(code[:31]), 400, "bad_request")
        self.assertEqual(body["field"], "code")
        body = self._assert_error(
            self._claim(code, device_uuid="NOT-A-UUID"), 400, "bad_request"
        )
        self.assertEqual(body["field"], "device_uuid")
        body = self._assert_error(
            self._claim(code, device_name="x" * 65), 400, "bad_request"
        )
        self.assertEqual(body["field"], "device_name")
        # A refused request leaves the code unspent.
        self.assertEqual(self._claim(code, device_name="").status_code, 200)

    def test_claim_rate_limited_per_ip(self):
        for __ in range(10):
            self._assert_error(self._claim("U" * 32), 401, "code_invalid")
        # The limit applies before the code is looked up: a valid one is refused.
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        res = self._claim(code)
        body = self._assert_error(res, 429, "rate_limited")
        self.assertTrue(1 <= body["retry_after"] <= 900)
        self.assertEqual(res.headers["Retry-After"], str(body["retry_after"]))
        self.assertEqual(device.sudo().state, "pending")
        # Failures older than the window no longer count.
        self.env.cr.execute(
            "UPDATE erplibre_mobile_pairing_attempt SET create_date = %s",
            [fields.Datetime.now() - timedelta(minutes=16)],
        )
        self.assertEqual(self._claim(code).status_code, 200)

    def test_claim_reuses_device(self):
        active = self._device(self.user_a)
        pending, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        res = self._claim(code, device_uuid=active.device_uuid)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["application"]["device_uuid"], active.device_uuid)
        self.assertFalse(pending.exists())
        self.assertEqual(self._devices_of(self.user_a), active)
        self.assertTrue(active.sudo()._check_key(res.json()["credentials"]["key"]))

    def test_claim_other_user_uuid_ignored(self):
        other = self._device(self.user_b)
        pending, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        res = self._claim(code, device_uuid=other.device_uuid)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["application"]["device_uuid"], pending.device_uuid)
        self.assertEqual(pending.sudo().user_id, self.user_a)
        self.assertEqual(pending.sudo().state, "active")
        self.assertEqual(self._devices_of(self.user_b), other)

    def test_claim_hardware_blocked(self):
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.block_revoked_hardware", "True"
        )
        self._device(
            self.user_b,
            state="revoked",
            hardware_hash=hash_secret("hw-example-lost"),
            hardware_blocked=True,
        )
        device, code = self.env["erplibre.mobile.device"]._create_pending(self.user_a)
        self._assert_error(
            self._claim(code, hardware_id="hw-example-lost"), 403, "hardware_blocked"
        )
        self.assertEqual(device.sudo().state, "pending")
        self.assertFalse(device.sudo().apikey_id)

    def test_claim_share_user(self):
        device, code = (
            self.env["erplibre.mobile.device"].sudo()._create_pending(self.user_portal)
        )
        self._assert_error(self._claim(code), 403, "user_not_allowed")
        self.assertEqual(device.state, "pending")
        self.assertFalse(device.apikey_id)

    def test_claim_no_secret_echo(self):
        Device = self.env["erplibre.mobile.device"]
        with self.assertLogs("odoo", level="DEBUG") as logs:
            device, code = Device._create_pending(self.user_a)
            success = self._claim(code)
            reuse = self._claim(code)
        self.assertEqual(success.status_code, 200)
        self.assertEqual(reuse.status_code, 401)
        key = success.json()["credentials"]["key"]
        output = "\n".join(logs.output)
        for res in (success, reuse):
            self.assertNotIn(code, res.text)
        self.assertNotIn(code, output)
        self.assertNotIn(key, output)
        # The device UUID renews the key: the log names the device by id.
        # SQL tracing prints the device row itself; every other logger is
        # checked.
        messages = "\n".join(
            record.getMessage()
            for record in logs.records
            if record.name != "odoo.sql_db"
        )
        self.assertNotIn(device.sudo().device_uuid, messages)

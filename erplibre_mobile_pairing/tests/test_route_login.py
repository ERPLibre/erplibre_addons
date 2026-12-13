# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
import time
from unittest.mock import MagicMock, patch

from odoo.tests import tagged

from odoo.addons.auth_totp.models.totp import hotp

from ..tools import hash_secret, rate_subject
from .common import PairingHttpCase

LOGIN = "/erplibre_mobile/pair/login"
PASSWORD_A = "Pair-A-example-1"
TOTP_SECRET = base64.b32encode(b"pairing-example-key!").decode()


@tagged("post_install", "-at_install")
class TestRouteLogin(PairingHttpCase):
    def _devices_of(self, user):
        return (
            self.env["erplibre.mobile.device"]
            .sudo()
            .search([("user_id", "=", user.id)])
        )

    def _login(self, login="pair_a@example.org", password=PASSWORD_A, **values):
        """POST a login pairing on the test database; return the response."""
        payload = {"db": self.env.cr.dbname, "login": login, "password": password}
        payload.update(values)
        return self._post(LOGIN, payload)

    def _assert_error(self, res, status, error):
        """Check the status, the error code and the error body's base keys."""
        body = res.json()
        self.assertEqual(res.status_code, status)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertIs(body["ok"], False)
        self.assertEqual(body["error"], error)
        self.assertIsInstance(body["message"], str)
        return body

    def _enable_totp(self):
        self.user_a.sudo().totp_secret = TOTP_SECRET

    def _totp_code(self, step=0):
        """Return the TOTP code of ``user_a`` for the 30 s step ``step`` from now."""
        counter = int(time.time() // 30) + step
        return str(hotp(base64.b32decode(TOTP_SECRET), counter)).zfill(6)

    def test_login_success(self):
        logs = self.env["res.users.log"].sudo()
        before = logs.search_count([("create_uid", "=", self.user_a.id)])
        res = self._login(phone_model="Pixel 9")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        body = res.json()
        self.assertIs(body["ok"], True)
        self.assertEqual(body["application"]["username"], "pair_a@example.org")
        self.assertEqual(body["application"]["device_name"], "Pixel 9")
        self.assertEqual(body["credentials"]["uid"], self.user_a.id)
        device = self._devices_of(self.user_a)
        self.assertEqual(device.device_uuid, body["application"]["device_uuid"])
        self.assertEqual(device.state, "active")
        self.assertTrue(device._check_key(body["credentials"]["key"]))
        self.assertEqual(device.apikey_id.user_id, self.user_a)
        # No login is recorded: login_date, which email 2FA codes derive from,
        # stays as it was.
        self.assertEqual(
            logs.search_count([("create_uid", "=", self.user_a.id)]), before
        )

    def test_attempt_subject_is_hashed(self):
        self._login(login="Pair_A@example.org", password="wrong-example")
        attempt = self.env["erplibre.mobile.pairing.attempt"].sudo().search([], limit=1)
        self.assertEqual(attempt.route, "login")
        subject = rate_subject(self.env, "login", "pair_a@example.org")
        self.assertEqual(attempt.subject, subject)
        # Keyed by the database secret: a guessed login cannot be checked
        # against the stored digest without it.
        self.assertNotEqual(subject, hash_secret("login:pair_a@example.org"))
        self.assertNotIn("pair_a", str(attempt.read()[0]).lower())

    def test_login_wrong_password(self):
        body = self._assert_error(
            self._login(password="wrong-example"), 401, "credentials_invalid"
        )
        self.assertEqual(set(body), {"ok", "error", "message"})
        self.assertFalse(self._devices_of(self.user_a))

    def test_login_unknown_login_hashes_password(self):
        # An unknown login costs the hashing of a wrong password: the answer
        # time does not tell whether the login exists.
        Users = type(self.env["res.users"])
        real = Users._crypt_context
        contexts = []

        def spy(users):
            context = MagicMock(wraps=real(users))
            contexts.append(context)
            return context

        with patch.object(Users, "_crypt_context", spy):
            self._assert_error(
                self._login(login="nobody@example.org"), 401, "credentials_invalid"
            )
        self.assertEqual(sum(context.verify.call_count for context in contexts), 1)

    def test_login_other_address_failures_do_not_lock_out(self):
        # Failures sent from another address spend the budget of that
        # address only: the user's own address still pairs.
        subject = rate_subject(self.env, "login", "pair_a@example.org")
        attempts = self.env["erplibre.mobile.pairing.attempt"]
        for __ in range(5):
            attempts._record_failure("198.51.100.7", subject, "login")
        res = self._login()
        self.assertEqual(res.status_code, 200)

    def test_login_unknown_login(self):
        unknown = self._assert_error(
            self._login(login="nobody@example.org"), 401, "credentials_invalid"
        )
        wrong = self._assert_error(
            self._login(password="wrong-example"), 401, "credentials_invalid"
        )
        # The client cannot tell an unknown login from a wrong password.
        self.assertEqual(unknown, wrong)

    def test_login_rate_limited_per_login(self):
        for __ in range(5):
            self._assert_error(
                self._login(password="wrong-example"), 401, "credentials_invalid"
            )
        # The limit applies before the password is checked: a right one is refused.
        res = self._login()
        body = self._assert_error(res, 429, "rate_limited")
        self.assertTrue(1 <= body["retry_after"] <= 900)
        self.assertEqual(res.headers["Retry-After"], str(body["retry_after"]))
        self.assertFalse(self._devices_of(self.user_a))
        # The subject is the login: another login from the same address passes.
        res = self._login(login="pair_b@example.org", password="Pair-B-example-2")
        self.assertEqual(res.status_code, 200)

    def test_login_cannot_spend_user_budget(self):
        # A login typed as another subject kind maps to a subject of its own:
        # its failures never reach the per-user budget of 2FA guesses.
        for __ in range(5):
            self._assert_error(
                self._login(login=f"user:{self.user_a.id}", password="wrong-example"),
                401,
                "credentials_invalid",
            )
        res = self._login()
        self.assertEqual(res.status_code, 200)

    def test_login_totp_required(self):
        self._enable_totp()
        body = self._assert_error(self._login(), 401, "totp_required")
        self.assertEqual(body["mfa_type"], "totp")
        self.assertFalse(self._devices_of(self.user_a))

    def test_login_totp_invalid(self):
        self._enable_totp()
        # A code that no step of the accepted window yields.
        valid = {self._totp_code(step) for step in range(-2, 3)}
        wrong = next(
            code
            for code in ("000000", "111111", "222222", "333333", "444444")
            if code not in valid
        )
        self._assert_error(self._login(totp_code=wrong), 401, "totp_invalid")
        self.assertFalse(self._devices_of(self.user_a))

    def test_login_totp_ok(self):
        self._enable_totp()
        res = self._login(totp_code=self._totp_code())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["credentials"]["uid"], self.user_a.id)

    def test_login_totp_code_single_use(self):
        self._enable_totp()
        code = self._totp_code()
        self.assertEqual(self._login(totp_code=code).status_code, 200)
        self._assert_error(self._login(totp_code=code), 401, "totp_invalid")
        self.assertEqual(len(self._devices_of(self.user_a)), 1)

    def test_login_totp_code_shape(self):
        self._enable_totp()
        body = self._assert_error(self._login(totp_code="12345"), 400, "bad_request")
        self.assertEqual(body["field"], "totp_code")

    def test_login_mfa_unsupported(self):
        with patch.object(
            type(self.env["res.users"]), "_mfa_type", lambda self: "totp_mail"
        ):
            body = self._assert_error(
                self._login(totp_code="123456"), 403, "mfa_unsupported"
            )
        self.assertEqual(body["mfa_type"], "totp_mail")
        self.assertFalse(self._devices_of(self.user_a))

    def test_login_share_user(self):
        self.user_portal.sudo().password = "Portal-example-3"
        self._assert_error(
            self._login(login="pair_portal@example.org", password="Portal-example-3"),
            403,
            "user_not_allowed",
        )
        self.assertFalse(self._devices_of(self.user_portal))

    def _block_hardware(self):
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.block_revoked_hardware", "True"
        )

    def test_login_hardware_blocked(self):
        self._block_hardware()
        self._device(
            self.user_b,
            state="revoked",
            hardware_hash=hash_secret("hw-example-lost"),
            hardware_blocked=True,
        )
        self._assert_error(
            self._login(hardware_id="hw-example-lost"), 403, "hardware_blocked"
        )
        self.assertFalse(self._devices_of(self.user_a))
        # Another phone of the same user pairs.
        res = self._login(hardware_id="hw-example-other")
        self.assertEqual(res.status_code, 200)
        self.env["ir.config_parameter"].sudo().set_param(
            "erplibre_mobile_pairing.block_revoked_hardware", "False"
        )
        res = self._login(hardware_id="hw-example-lost")
        self.assertEqual(res.status_code, 200)

    def test_login_hardware_self_revoked_does_not_block(self):
        # A revocation without the administrator's block, by another user
        # who sent the same phone identifier, blocks nothing.
        self._block_hardware()
        self._device(
            self.user_b, state="revoked", hardware_hash=hash_secret("hw-example-lost")
        )
        res = self._login(hardware_id="hw-example-lost")
        self.assertEqual(res.status_code, 200)

    def test_login_hardware_checked_after_password(self):
        # Before the credentials pass, a blocked phone answers as any other.
        self._block_hardware()
        self._device(
            self.user_b,
            state="revoked",
            hardware_hash=hash_secret("hw-example-lost"),
            hardware_blocked=True,
        )
        self._assert_error(
            self._login(password="wrong-example", hardware_id="hw-example-lost"),
            401,
            "credentials_invalid",
        )

    def test_login_reuses_own_device(self):
        active = self._device(self.user_a)
        res = self._login(device_uuid=active.device_uuid)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["application"]["device_uuid"], active.device_uuid)
        self.assertEqual(self._devices_of(self.user_a), active)

    def test_login_revoked_uuid_new_device(self):
        revoked = self._device(self.user_a, state="revoked")
        res = self._login(device_uuid=revoked.device_uuid)
        self.assertEqual(res.status_code, 200)
        uuid = res.json()["application"]["device_uuid"]
        self.assertNotEqual(uuid, revoked.device_uuid)
        self.assertEqual(revoked.sudo().state, "revoked")
        self.assertEqual(len(self._devices_of(self.user_a)), 2)

    def test_login_logs_no_secret(self):
        with self.assertLogs("odoo", level="DEBUG") as logs:
            success = self._login()
            failure = self._login(password="wrong-example")
        self.assertEqual(success.status_code, 200)
        self.assertEqual(failure.status_code, 401)
        key = success.json()["credentials"]["key"]
        output = "\n".join(logs.output)
        self.assertNotIn(PASSWORD_A, output)
        self.assertNotIn("wrong-example", output)
        self.assertNotIn(key, output)
        for res in (success, failure):
            self.assertNotIn(PASSWORD_A, res.text)
        # The device UUID renews the key: the log names the device by id.
        # SQL tracing prints the device row itself; every other logger is
        # checked.
        messages = "\n".join(
            record.getMessage()
            for record in logs.records
            if record.name != "odoo.sql_db"
        )
        uuid = success.json()["application"]["device_uuid"]
        self.assertNotIn(uuid, messages)

    def test_login_cooldown_logs_no_login(self):
        # Odoo's per-IP cooldown fires after one failure; its refusal logs the
        # user it is given, and that must not be what was typed as the login.
        self.env["ir.config_parameter"].sudo().set_param("base.login_cooldown_after", 1)
        registry = self.env.registry

        def clear_failures():
            getattr(registry, "_login_failures", {}).clear()

        # The failure counts live on the registry, outside the transaction:
        # cleared first, the first attempt is a counted failure, the second
        # one meets the cooldown.
        clear_failures()
        self.addCleanup(clear_failures)
        typed = "Typed-As-Login-example-7"
        with self.assertLogs("odoo", level="DEBUG") as logs:
            self._assert_error(
                self._login(login=typed, password="wrong-example"),
                401,
                "credentials_invalid",
            )
            self._assert_error(
                self._login(login=typed, password="wrong-example"),
                401,
                "credentials_invalid",
            )
        # SQL tracing (``--log-level=debug_sql``) prints every query with its
        # parameters, the lookup by login included; every other logger is
        # checked.
        output = "\n".join(
            record.getMessage()
            for record in logs.records
            if record.name != "odoo.sql_db"
        )
        self.assertEqual(output.count("Login attempt ignored"), 1)
        self.assertIn(rate_subject(self.env, "login", typed.lower()), output)
        self.assertNotIn(typed.lower(), output.lower())

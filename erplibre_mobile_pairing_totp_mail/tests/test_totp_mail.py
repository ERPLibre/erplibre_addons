# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import time
from unittest.mock import patch

from odoo.exceptions import AccessDenied, UserError
from odoo.tests import tagged

from odoo.addons.auth_totp.models.totp import hotp
from odoo.addons.base.models.ir_mail_server import MailDeliveryException
from odoo.addons.erplibre_mobile_pairing.tests.common import PairingHttpCase
from odoo.addons.erplibre_mobile_pairing.tools import rate_subject

INFO = "/erplibre_mobile/pair/info"
LOGIN = "/erplibre_mobile/pair/login"
MAIL_CODE = "/erplibre_mobile/pair/mail_code"
LOGIN_A = "pair_a@example.org"
PWD_A = "Pair-A-example-1"
ENABLED = "erplibre_mobile_pairing.totp_mail_enabled"


@tagged("post_install", "-at_install")
class TestTotpMail(PairingHttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        icp = cls.env["ir.config_parameter"].sudo()
        # Every user without an authenticator app falls under email 2FA.
        icp.set_param("auth_totp.policy", "all_required")
        icp.set_param(ENABLED, True)

    def _set_enabled(self, value):
        self.env["ir.config_parameter"].sudo().set_param(ENABLED, value)

    def _payload(self, **values):
        payload = {"db": self.env.cr.dbname, "login": LOGIN_A, "password": PWD_A}
        payload.update(values)
        return payload

    def _assert_error(self, res, status, error):
        """Check the status, the error code and the error body's base keys."""
        body = res.json()
        self.assertEqual(res.status_code, status)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertIs(body["ok"], False)
        self.assertEqual(body["error"], error)
        self.assertIsInstance(body["message"], str)
        return body

    def _patch_send(self, **kwargs):
        """Replace ``_send_totp_mail_code`` on the registry class with a mock."""
        return patch.object(
            type(self.env["res.users"]),
            "_send_totp_mail_code",
            autospec=True,
            **kwargs,
        )

    def _devices_of(self, user):
        return (
            self.env["erplibre.mobile.device"]
            .sudo()
            .search([("user_id", "=", user.id)])
        )

    def _current_code(self):
        """Return the email 2FA code of ``user_a`` from its current key."""
        user = self.user_a.sudo()
        # The route recorded a login in its own cache: read it again.
        user.invalidate_recordset(["log_ids", "login_date"])
        return user._get_totp_mail_code()[0]

    def _mail_code(self):
        """Ask ``pair/mail_code`` for ``user_a``; return the code it sends."""
        with self._patch_send() as send:
            res = self._post(MAIL_CODE, self._payload())
        self.assertEqual(res.status_code, 200)
        send.assert_called_once()
        return self._current_code()

    def test_login_with_mail_code(self):
        db = self.env.cr.dbname
        res = self._post(LOGIN, {"db": db, "login": LOGIN_A, "password": PWD_A})
        self.assertEqual((res.status_code, res.json()["mfa_type"]), (401, "totp_mail"))
        code = self._mail_code()
        res = self._post(
            LOGIN, {"db": db, "login": LOGIN_A, "password": PWD_A, "totp_code": code}
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["credentials"]["uid"], self.user_a.id)
        self.assertEqual(self._devices_of(self.user_a).state, "active")

    def test_login_mail_code_single_use(self):
        code = self._mail_code()
        res = self._post(LOGIN, self._payload(totp_code=code))
        self.assertEqual(res.status_code, 200)
        self._assert_error(
            self._post(LOGIN, self._payload(totp_code=code)), 401, "totp_invalid"
        )
        self.assertEqual(len(self._devices_of(self.user_a)), 1)

    def test_login_mail_code_requires_mail_code(self):
        # A code of the current key that pair/mail_code did not send, such
        # as the code of a web login mail, does not pair.
        code = self._current_code()
        self._assert_error(
            self._post(LOGIN, self._payload(totp_code=code)), 401, "totp_invalid"
        )
        self.assertFalse(self._devices_of(self.user_a))

    def test_mail_code_kills_previous_code(self):
        previous = self._current_code()
        code = self._mail_code()
        self.assertNotEqual(previous, code)
        self._assert_error(
            self._post(LOGIN, self._payload(totp_code=previous)), 401, "totp_invalid"
        )

    def test_mail_code_capped_per_user_across_addresses(self):
        attempts = self.env["erplibre.mobile.pairing.attempt"]
        subject = rate_subject(self.env, "mail", self.user_a.id)
        for __ in range(5):
            attempts._record_failure(False, subject, "mail_code")
        with self._patch_send() as send:
            self._assert_error(
                self._post(MAIL_CODE, self._payload()), 429, "rate_limited"
            )
        send.assert_not_called()

    def test_mail_code_counts_each_mail(self):
        for __ in range(5):
            self._mail_code()
        with self._patch_send() as send:
            self._assert_error(
                self._post(MAIL_CODE, self._payload()), 429, "rate_limited"
            )
        send.assert_not_called()

    def test_info_feature(self):
        res = self.url_open(INFO)
        self.assertEqual(res.status_code, 200)
        self.assertIs(res.json()["features"]["totp_mail"], True)
        self._set_enabled(False)
        res = self.url_open(INFO)
        self.assertIs(res.json()["features"]["totp_mail"], False)

    def test_mail_code_sends(self):
        with self._patch_send() as send:
            res = self._post(MAIL_CODE, self._payload())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Cache-Control"], "no-store")
        self.assertEqual(res.json(), {"ok": True})
        send.assert_called_once_with(self.user_a)

    def test_mail_code_setting_off(self):
        self._set_enabled(False)
        with self._patch_send() as send:
            body = self._assert_error(
                self._post(MAIL_CODE, self._payload()), 403, "mfa_unsupported"
            )
        self.assertEqual(body["mfa_type"], "totp_mail")
        send.assert_not_called()

    def test_mail_code_wrong_password(self):
        with self._patch_send() as send:
            self._assert_error(
                self._post(MAIL_CODE, self._payload(password="wrong-example")),
                401,
                "credentials_invalid",
            )
        send.assert_not_called()
        attempt = self.env["erplibre.mobile.pairing.attempt"].sudo().search([], limit=1)
        self.assertEqual(attempt.route, "mail_code")

    def test_mail_code_rate_limited(self):
        with self._patch_send(side_effect=AccessDenied()):
            res = self._post(MAIL_CODE, self._payload())
        body = self._assert_error(res, 429, "rate_limited")
        self.assertEqual(body["retry_after"], 3600)
        self.assertEqual(res.headers["Retry-After"], "3600")

    def test_mail_code_refused_while_user_limited(self):
        attempts = self.env["erplibre.mobile.pairing.attempt"]
        for __ in range(5):
            attempts._record_failure(
                False, rate_subject(self.env, "user", self.user_a.id), "login"
            )
        with self._patch_send() as send:
            self._assert_error(
                self._post(MAIL_CODE, self._payload()), 429, "rate_limited"
            )
        send.assert_not_called()

    def test_mail_code_cannot_spend_user_budget(self):
        # A login typed as the user's subject counts under a login subject:
        # the user still gets a code.
        typed = self._payload(login=f"user:{self.user_a.id}", password="wrong-example")
        for __ in range(5):
            self._assert_error(self._post(MAIL_CODE, typed), 401, "credentials_invalid")
        with self._patch_send() as send:
            res = self._post(MAIL_CODE, self._payload())
        self.assertEqual(res.status_code, 200)
        send.assert_called_once()

    def test_mail_code_no_email(self):
        with self._patch_send(side_effect=UserError("No email address.")):
            self._assert_error(
                self._post(MAIL_CODE, self._payload()), 409, "mail_unavailable"
            )

    def test_mail_code_send_failure(self):
        with self._patch_send(side_effect=MailDeliveryException("Unreachable")):
            self._assert_error(
                self._post(MAIL_CODE, self._payload()), 409, "mail_unavailable"
            )

    def test_login_mail_code_invalid(self):
        user = self.user_a.sudo()
        key = user._get_totp_mail_key()
        counter = int(time.time() // 3600)
        # Odoo accepts the code of the previous, current and next hour.
        valid = {str(hotp(key, counter + step)).zfill(6) for step in range(-1, 2)}
        wrong = next(
            code for code in ("000000", "111111", "222222") if code not in valid
        )
        self._assert_error(
            self._post(LOGIN, self._payload(totp_code=wrong)), 401, "totp_invalid"
        )
        self.assertFalse(self._devices_of(self.user_a))

    def test_login_mail_setting_off(self):
        self._set_enabled(False)
        code = self.user_a.sudo()._get_totp_mail_code()[0]
        body = self._assert_error(
            self._post(LOGIN, self._payload(totp_code=code)), 403, "mfa_unsupported"
        )
        self.assertEqual(body["mfa_type"], "totp_mail")
        self.assertFalse(self._devices_of(self.user_a))

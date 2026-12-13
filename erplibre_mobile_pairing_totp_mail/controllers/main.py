# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging

from odoo import SUPERUSER_ID, http
from odoo.exceptions import AccessDenied, UserError
from odoo.http import request

from odoo.addons.base.models.ir_mail_server import MailDeliveryException
from odoo.addons.erplibre_mobile_pairing.controllers.main import (
    ErplibreMobilePairingController,
)
from odoo.addons.erplibre_mobile_pairing.exceptions import PairingError
from odoo.addons.erplibre_mobile_pairing.tools import rate_subject

_logger = logging.getLogger(__name__)

# Seconds Odoo's email 2FA counts its sent mails over, per user and address.
MAIL_LIMIT_WINDOW_SECONDS = 3600


class ErplibreMobilePairingTotpMailController(ErplibreMobilePairingController):
    @http.route(
        "/erplibre_mobile/pair/mail_code",
        type="http",
        auth="none",
        methods=["POST"],
        csrf=False,
        # auth='none' routes default to a read-only cursor; the mail writes.
        readonly=False,
    )
    def pair_mail_code(self, **kwargs):
        """Email the 2FA code of a user under email 2FA, once the password matches.

        The rate-limit subject is the login, counted per client address, as
        in ``pair/login``. Each mail sent also counts against the user, from
        all addresses: ``RATE_MAX_PER_SUBJECT`` mails per window. The mail
        goes through Odoo's own template and limit; that limit reached
        answers ``rate_limited`` for its whole window.

        A login is recorded first, as Odoo's web login does before its own
        mail: the email 2FA key derives from the last login, so every code
        sent before, a web login's included, stops matching. The code sent
        is then armed: it is the only one ``pair/login`` and ``pair/renew``
        accept, once (``erplibre.mobile.pairing.otp``).
        """
        # An auth='none' request has no user: the superuser reads the user
        # and its 2FA kind.
        request.update_env(user=SUPERUSER_ID)
        ip = self._client_ip()
        subject = False
        try:
            body = self._json_body()
            db = self._field(body, "db", required=True)
            login = self._field(body, "login", required=True)
            password = self._field(body, "password", required=True)
            self._check_db(db)
            subject = rate_subject(request.env, "login", login.lower())
            self._rate(ip, subject)
            try:
                user = request.env["res.users"]._erplibre_mobile_check_password(
                    login, password
                )
            except AccessDenied as err:
                raise PairingError("credentials_invalid") from err
            # While the user's budget of 2FA guesses is spent, a new code
            # is of no use: none is sent.
            self._rate(False, self._user_subject(user))
            mfa_type = user._mfa_type()
            if not (
                mfa_type == "totp_mail" and user._erplibre_mobile_totp_mail_enabled()
            ):
                # A user without 2FA has no kind to name in the body.
                extra = {"mfa_type": mfa_type} if mfa_type else {}
                raise PairingError("mfa_unsupported", **extra)
            mail_subject = rate_subject(request.env, "mail", user.id)
            self._rate(False, mail_subject)
            # As the user, else the login is recorded for the superuser.
            user.with_user(user)._update_last_login()
            user.invalidate_recordset(["log_ids", "login_date"])
            try:
                user.sudo()._send_totp_mail_code()
            except AccessDenied as err:
                raise PairingError(
                    "rate_limited", retry_after=MAIL_LIMIT_WINDOW_SECONDS
                ) from err
            except (UserError, MailDeliveryException) as err:
                # No email address on the user, or the mail server refused.
                raise PairingError("mail_unavailable") from err
            request.env["erplibre.mobile.pairing.otp"]._arm_mail(
                user, user.sudo()._get_totp_mail_key()
            )
            # Each mail sent spends one event of the user's mail budget.
            request.env["erplibre.mobile.pairing.attempt"]._record_failure(
                False, mail_subject, "mail_code"
            )
        except PairingError as err:
            return self._error(err, ip, subject, "mail_code")
        _logger.info("Pairing mail_code: code sent to user %s", user.id)
        return self._reply({"ok": True})

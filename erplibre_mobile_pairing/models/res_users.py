# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
import secrets

from odoo import _, api, fields, models
from odoo.exceptions import AccessDenied, AccessError, UserError

from odoo.addons.auth_totp.models.totp import TOTP
from odoo.addons.base.models.res_users import check_identity

from ..exceptions import PairingError
from ..tools import rate_subject

# Hash of a random password, made once per process by the first login that
# matches no user, then verified against by every such login.
_DUMMY_PASSWORD_HASH = []


class ResUsers(models.Model):
    _inherit = "res.users"

    erplibre_mobile_device_ids = fields.One2many(
        "erplibre.mobile.device", "user_id", string="Mobile Devices"
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["erplibre_mobile_device_ids"]

    def write(self, vals):
        res = super().write(vals)
        if any(
            name in ("active", "groups_id")
            or name.startswith(("in_group_", "sel_groups_"))
            for name in vals
        ):
            self._erplibre_mobile_revoke_lost_devices()
        return res

    def _erplibre_mobile_revoke_lost_devices(self):
        """Revoke the active devices of the users that left the active internals.

        A device pairs only for an active internal user; a user archived or
        moved out of the internal users keeps no device, so a reactivated
        user pairs again.
        """
        lost = self.sudo().filtered(
            lambda user: not (user.active and user._is_internal())
        )
        if lost:
            self.env["erplibre.mobile.device"].sudo().search(
                [("user_id", "in", lost.ids), ("state", "=", "active")]
            )._revoke()

    @check_identity
    def action_erplibre_mobile_pair(self):
        """Open the pairing dialog once the current user re-entered a password."""
        return self._erplibre_mobile_open_pairing_wizard()

    def _erplibre_mobile_check_can_pair(self):
        """Raise unless the current user may pair a device for this user.

        A user pairs for themselves; an administrator pairs for anyone. The
        target must be an active internal user.
        """
        self.ensure_one()
        if self != self.env.user and not self.env.user._is_system():
            raise AccessError(
                _("Only an administrator can pair a mobile device for another user.")
            )
        if not (self._is_internal() and self.active):
            raise UserError(_("Only an active internal user can pair a mobile device."))

    def _erplibre_mobile_open_pairing_wizard(self):
        """Check who may pair, then return the action of a new pairing dialog."""
        self._erplibre_mobile_check_can_pair()
        wizard = self.env["erplibre.mobile.pairing.wizard"].create({"user_id": self.id})
        return wizard._get_action()

    @api.model
    def _erplibre_mobile_pairing_features(self):
        """Return the pairing methods the ``info`` route announces to the app.

        ``totp_mail`` is False here; the email 2FA bridge module overrides it.
        """
        return {"qr": True, "login": True, "totp_mail": False}

    @api.model
    def _erplibre_mobile_check_password(self, login, password):
        """Return the user whose ``login`` and ``password`` match.

        Raise ``AccessDenied`` otherwise. The lookup and the check are
        Odoo's own, inside its login cooldown, but no login is recorded:
        ``login_date`` stays as it is, and with it the email 2FA code
        derived from it. While the cooldown holds, even a right password
        raises ``AccessDenied``.

        The cooldown logs the ``user`` it is given when it refuses an
        attempt; it gets the rate-limit subject of the lowercased login, a
        keyed digest, so a password typed as a login never reaches the log.
        A login that matches no user costs the hashing of a wrong password,
        so the answer time does not tell whether a login exists.
        """
        users = self.sudo()
        subject = rate_subject(self.env, "login", login.lower())
        with users._assert_can_auth(user=subject):
            user = users.search(
                users._get_login_domain(login),
                order=users._get_login_order(),
                limit=1,
            )
            if not user:
                crypt = users._crypt_context()
                if not _DUMMY_PASSWORD_HASH:
                    _DUMMY_PASSWORD_HASH.append(crypt.hash(secrets.token_urlsafe(24)))
                crypt.verify(password, _DUMMY_PASSWORD_HASH[0])
                raise AccessDenied()
            user.with_user(user)._check_credentials(
                {"login": login, "password": password, "type": "password"},
                {"interactive": True},
            )
        return self.browse(user.id)

    @api.model
    def _erplibre_mobile_mfa_supported(self, mfa_type):
        """Tell whether a user with 2FA kind ``mfa_type`` may pair by login.

        None (no 2FA) and ``totp`` (authenticator app) are supported here;
        the email 2FA bridge module adds ``totp_mail``.
        """
        return mfa_type in (None, "totp")

    def _erplibre_mobile_check_mfa(self, totp_code):
        """Raise a ``PairingError`` unless the 2FA of this user is satisfied.

        ``totp_code`` is the validated 6-digit string, or None when not
        sent. A user without 2FA passes whatever the code. Odoo's check runs
        first, with its own limits; the code is then spent
        (``_erplibre_mobile_spend_code``), so it pairs once.
        """
        self.ensure_one()
        mfa_type = self._mfa_type()
        if mfa_type is None:
            return
        if not self._erplibre_mobile_mfa_supported(mfa_type):
            raise PairingError("mfa_unsupported", mfa_type=mfa_type)
        if not totp_code:
            raise PairingError("totp_required", mfa_type=mfa_type)
        try:
            # Odoo compares the code as an integer, as its login form does.
            self._totp_check(int(totp_code))
        except AccessDenied as err:
            raise PairingError("totp_invalid") from err
        self._erplibre_mobile_spend_code(int(totp_code))

    def _erplibre_mobile_totp_counter(self, code):
        """Return ``(key, counter)``: the 2FA key and the step ``code`` matches.

        ``key`` is the bytes the code derives from, ``counter`` the time step
        at which it matches, None when none does. This module reads the
        authenticator app's key; the email 2FA bridge module adds its own.
        """
        key = base64.b32decode(self.sudo().totp_secret)
        return key, TOTP(key).match(code)

    def _erplibre_mobile_spend_code(self, code):
        """Spend the 2FA ``code`` Odoo accepted; ``totp_invalid`` when spent."""
        self.ensure_one()
        key, counter = self._erplibre_mobile_totp_counter(code)
        if counter is None:
            raise PairingError("totp_invalid")
        self.env["erplibre.mobile.pairing.otp"]._spend(self, key, counter)

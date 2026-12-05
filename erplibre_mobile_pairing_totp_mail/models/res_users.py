# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, models
from odoo.tools import str2bool

from odoo.addons.auth_totp.models.totp import TOTP
from odoo.addons.erplibre_mobile_pairing.const import ICP_PREFIX

# Boolean setting, off when absent: email 2FA users may pair by login.
TOTP_MAIL_ENABLED_PARAM = ICP_PREFIX + "totp_mail_enabled"


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.model
    def _erplibre_mobile_totp_mail_enabled(self):
        """Tell whether the email 2FA setting of the pairing is on."""
        # get_param answers False when the parameter is absent.
        raw = self.env["ir.config_parameter"].sudo().get_param(TOTP_MAIL_ENABLED_PARAM)
        return str2bool(raw, False)

    @api.model
    def _erplibre_mobile_pairing_features(self):
        """Announce ``totp_mail`` as the email 2FA setting stands."""
        features = super()._erplibre_mobile_pairing_features()
        features["totp_mail"] = self._erplibre_mobile_totp_mail_enabled()
        return features

    @api.model
    def _erplibre_mobile_mfa_supported(self, mfa_type):
        """Add ``totp_mail`` to the supported 2FA kinds while the setting is on."""
        return super()._erplibre_mobile_mfa_supported(mfa_type) or (
            mfa_type == "totp_mail" and self._erplibre_mobile_totp_mail_enabled()
        )

    def _erplibre_mobile_totp_counter(self, code):
        """Match ``code`` against the email 2FA key, as Odoo's check does."""
        if self._mfa_type() != "totp_mail":
            return super()._erplibre_mobile_totp_counter(code)
        key = self.sudo()._get_totp_mail_key()
        return key, TOTP(key).match(code, window=3600, timestep=3600)

    def _erplibre_mobile_spend_code(self, code):
        """Under email 2FA, require the code that ``pair/mail_code`` sent.

        The armed code is spent first (``_disarm_mail``), then the code is
        spent as any other.
        """
        if self._mfa_type() == "totp_mail":
            self.env["erplibre.mobile.pairing.otp"]._disarm_mail(
                self, self.sudo()._get_totp_mail_key()
            )
        return super()._erplibre_mobile_spend_code(code)

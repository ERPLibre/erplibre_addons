# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from odoo.addons.base.models.res_users import check_identity


class ResUsers(models.Model):
    _inherit = "res.users"

    erplibre_mobile_device_ids = fields.One2many(
        "erplibre.mobile.device", "user_id", string="Mobile Devices"
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["erplibre_mobile_device_ids"]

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

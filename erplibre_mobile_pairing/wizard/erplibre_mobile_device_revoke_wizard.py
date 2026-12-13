# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import consteq

from odoo.addons.base.models.res_users import check_identity


class ErplibreMobileDeviceRevokeWizard(models.TransientModel):
    _name = "erplibre.mobile.device.revoke.wizard"
    _description = "ERPLibre mobile device revocation dialog"

    device_id = fields.Many2one("erplibre.mobile.device", required=True)
    offer_password_reset = fields.Boolean(compute="_compute_offer_password_reset")
    reset_password = fields.Boolean(
        help="Send the owner the mail that lets them choose a new password."
    )
    reset_email = fields.Char(
        "Reset mail recipient",
        compute="_compute_reset_email",
        help="The owner's email address, which receives the reset mail.",
    )
    reset_email_changed = fields.Boolean(compute="_compute_reset_email")

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        wizards._check_device()
        return wizards

    def write(self, vals):
        res = super().write(vals)
        if "device_id" in vals:
            self._check_device()
        return res

    def _check_device(self):
        """Raise unless the current user may revoke the devices now.

        ``_check_can_revoke`` raises ``AccessError`` for a device of another
        user, ``UserError`` for a revoked one. The dialog shows its device's
        name, read in sudo, so it may only point at a device that the current
        user may revoke. Checked on the
        stored rows, so a value given as a context default is refused too.
        """
        if self.env.su:
            return
        for wizard in self:
            wizard.device_id._check_can_revoke()

    @api.depends_context("uid")
    def _compute_offer_password_reset(self):
        offer = self.env["erplibre.mobile.device"]._get_pairing_settings()[
            "revoke_offers_password_reset"
        ]
        for wizard in self:
            wizard.offer_password_reset = offer

    @api.depends("device_id")
    def _compute_reset_email(self):
        """Show the owner's address, and whether it changed since pairing.

        Read in sudo: the dialog only points at a device that the current
        user may revoke, the owner's or any for an administrator. The
        address counts as changed when it differs from the one the owner had
        when the device was paired, or when none was recorded. A renewal
        does not record the address again: the app renews by password on
        its own once a holder of the key has had the key replaced.
        """
        for wizard in self:
            device = wizard.device_id.sudo()
            wizard.reset_email = device.user_id.email if device else False
            wizard.reset_email_changed = not (
                device
                and device.email_hash
                and consteq(device.email_hash, device._owner_email_hash())
            )

    @check_identity
    def action_confirm(self):
        """Revoke the device, then send the password reset mail if asked.

        The current user's password must have been checked in the last
        minutes, as for removing one of Odoo's own API keys. The owner and
        state checks run again here, as the current user. A revocation by an
        administrator also blocks the phone (setting
        ``block_revoked_hardware``); the owner's does not, so an owner cannot
        block the phone of another user whose identifier they sent.

        The mail is sent only when the setting offers it, whatever
        ``reset_password`` holds, and only to the address the owner had when
        the device was paired: a key holder may rewrite the address over
        RPC, and the link would reach them. A changed address returns a
        warning instead.

        The revocation never depends on the mail: Odoo refuses the mail of
        a user without an email address, or one the server cannot send,
        with a ``UserError`` that would roll the revocation back with it.
        The mail runs in a savepoint, and its failure returns a warning.
        """
        self.ensure_one()
        device = self.device_id
        device._check_can_revoke()
        device.sudo()._revoke(block_hardware=self.env.user._is_system())
        close = {"type": "ir.actions.act_window_close"}
        if not (self.offer_password_reset and self.reset_password):
            return close
        if self.reset_email_changed:
            return self._warning(
                _(
                    "The device is revoked, but the password reset mail was not "
                    "sent: the owner's email address changed since the phone "
                    "was paired. Check the address before sending a reset."
                ),
                close,
            )
        user = device.sudo().user_id
        try:
            with self.env.cr.savepoint():
                user.action_reset_password()
        except UserError as error:
            return self._warning(
                _(
                    "The device is revoked, but the password reset mail "
                    "was not sent: %(reason)s",
                    reason=error.args[0],
                ),
                close,
            )
        return close

    def _warning(self, message, close):
        """Return a sticky warning showing ``message``, then ``close``."""
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "warning",
                "sticky": True,
                "message": message,
                "next": close,
            },
        }

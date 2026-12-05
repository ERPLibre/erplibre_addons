# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import base64
import io

import qrcode

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from odoo.addons.base.models.res_users import check_identity

from ..tools import build_pairing_uri

# Fields only the dialog's own actions set, in sudo. ``readonly`` binds only
# the web client: over RPC, a dialog pointed at another user's device would
# read that device's name and code deadline, which are read in sudo.
PROTECTED_FIELDS = ("device_id", "qr_image")


class ErplibreMobilePairingWizard(models.TransientModel):
    _name = "erplibre.mobile.pairing.wizard"
    _description = "ERPLibre mobile pairing dialog"

    user_id = fields.Many2one("res.users", required=True, readonly=True)
    device_name = fields.Char(
        help="Name of the new device; the app proposes its own when left empty."
    )
    state = fields.Selection([("name", "Name"), ("qr", "QR code")], default="name")
    device_id = fields.Many2one("erplibre.mobile.device", readonly=True)
    code_deadline = fields.Datetime(related="device_id.code_deadline")
    qr_image = fields.Binary("QR code", attachment=False, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        # Checked on the created rows, so a value given as a context default
        # is refused as well.
        if not self.env.su and any(
            wizard[name] for wizard in wizards for name in PROTECTED_FIELDS
        ):
            raise AccessError(_("The pairing dialog sets this field itself."))
        return wizards

    def write(self, vals):
        if not self.env.su and any(
            name in vals for name in ("user_id",) + PROTECTED_FIELDS
        ):
            raise AccessError(_("The pairing dialog sets this field itself."))
        return super().write(vals)

    def _get_action(self):
        """Return the window action that shows this dialog."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "name": _("Pair a mobile device"),
            "target": "new",
            "views": [(False, "form")],
        }

    @check_identity
    def action_show_qr(self):
        """Issue a one-time pairing code and show it as a QR code.

        The code yields an API key, so the current user's password must have
        been checked in the last minutes, as for Odoo's own API keys. The
        wizard can be created over RPC with any ``user_id``, so the
        permission check runs again here, as the current user. A dialog
        already showing its code issues no other one. The QR image is the
        only place the clear code is kept.
        """
        self.ensure_one()
        self.check_access("write")
        if self.state != "name":
            return self._get_action()
        self.user_id._erplibre_mobile_check_can_pair()
        device, code = (
            self.env["erplibre.mobile.device"]
            .sudo()
            ._create_pending(self.user_id, (self.device_name or "").strip())
        )
        uri = build_pairing_uri(
            self.get_base_url(), self.env.cr.dbname, code, device.code_deadline
        )
        # ir.actions.report.barcode needs reportlab's renderPM backend, which
        # a pip-installed Odoo on Python 3.12 lacks; qrcode is already
        # required by auth_totp. Box size 6 gives a code about 300 px wide.
        png = io.BytesIO()
        qrcode.make(uri, box_size=6).save(png, format="PNG")
        self.sudo().write(
            {
                "state": "qr",
                "device_id": device.id,
                "qr_image": base64.b64encode(png.getvalue()),
            }
        )
        return self._get_action()

    def action_done(self):
        """Drop the QR image and close the dialog."""
        self.check_access("write")
        self.sudo().write({"qr_image": False})
        return {"type": "ir.actions.act_window_close"}

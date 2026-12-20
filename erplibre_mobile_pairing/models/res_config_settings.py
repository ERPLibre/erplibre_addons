# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import _, fields, models
from odoo.exceptions import ValidationError

from ..const import (
    DEFAULTS,
    ICP_PREFIX,
    KEY_LIFETIME_BOUNDS,
    RECONFIRM_BOUNDS,
    TOPIC_PREFIX_RE,
)
from .erplibre_mobile_device import is_valid_ntfy_url


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    erplibre_mobile_key_lifetime_days = fields.Integer(
        "Key lifetime (days)",
        config_parameter=ICP_PREFIX + "key_lifetime_days",
        default=DEFAULTS["key_lifetime_days"],
        help="Days a device API key stays valid; the app renews it before then.",
    )
    erplibre_mobile_reconfirm_days = fields.Integer(
        "Re-confirmation period (days)",
        config_parameter=ICP_PREFIX + "reconfirm_days",
        default=DEFAULTS["reconfirm_days"],
        help="Days after which a device asks its user to sign in again.",
    )
    # Stored by get_values/set_values rather than config_parameter: Odoo
    # deletes the parameter of an unticked Boolean, and a deleted parameter
    # reads back as DEFAULTS, so a True default could never be unticked.
    erplibre_mobile_auto_sync = fields.Boolean(
        "Automatic sync",
        help="Default of the phones: they sync on their own, without the "
        "sync button. Phones that follow Odoo apply it at their next sync.",
    )
    erplibre_mobile_poll_interval = fields.Selection(
        # Keys are const.POLL_INTERVALS; literal labels stay translatable.
        [
            ("1", "1 minute"),
            ("5", "5 minutes"),
            ("15", "15 minutes"),
            ("30", "30 minutes"),
        ],
        "Poll interval",
        config_parameter=ICP_PREFIX + "poll_interval_minutes",
        default=str(DEFAULTS["poll_interval_minutes"]),
        help="Default delay between two checks for changes when the app "
        "polls the server. Phones that follow Odoo apply it at their next "
        "sync.",
    )
    erplibre_mobile_ntfy_url = fields.Char(
        "ntfy server URL",
        config_parameter=ICP_PREFIX + "ntfy_url",
        default=DEFAULTS["ntfy_url"],
        help="Server that relays the change signal to the phones. "
        "Empty disables the signal.",
    )
    erplibre_mobile_ntfy_publish_token = fields.Char(
        "ntfy publish token",
        config_parameter=ICP_PREFIX + "ntfy_publish_token",
        default=DEFAULTS["ntfy_publish_token"],
        help="Token the server posts the change signal with: write access to "
        "the device topics. It never leaves the server.",
    )
    erplibre_mobile_ntfy_subscribe_token = fields.Char(
        "ntfy subscribe token",
        config_parameter=ICP_PREFIX + "ntfy_subscribe_token",
        default=DEFAULTS["ntfy_subscribe_token"],
        help="Token each phone receives when it pairs, to listen to its "
        "topic: give it read access only. Empty sends the phones no token.",
    )
    erplibre_mobile_ntfy_topic_prefix = fields.Char(
        "ntfy topic prefix",
        config_parameter=ICP_PREFIX + "ntfy_topic_prefix",
        default=DEFAULTS["ntfy_topic_prefix"],
        help="Start of every device topic: up to 32 letters, digits, " "'-' or '_'.",
    )
    erplibre_mobile_revoke_offers_password_reset = fields.Boolean(
        "Offer a password reset on revocation",
        config_parameter=ICP_PREFIX + "revoke_offers_password_reset",
        default=DEFAULTS["revoke_offers_password_reset"],
    )
    erplibre_mobile_block_revoked_hardware = fields.Boolean(
        "Block revoked hardware",
        config_parameter=ICP_PREFIX + "block_revoked_hardware",
        default=DEFAULTS["block_revoked_hardware"],
        help="Refuse to pair again a phone whose device an administrator "
        "revoked. The phone identifier comes from the app: this guards "
        "against a re-pairing by mistake, it does not stop a modified app.",
    )

    def get_values(self):
        res = super().get_values()
        settings = self.env["erplibre.mobile.device"]._get_pairing_settings()
        res["erplibre_mobile_auto_sync"] = settings["auto_sync"]
        return res

    def set_values(self):
        for settings in self:
            settings._check_erplibre_mobile_values()
        res = super().set_values()
        # Both states are written as text, "False" included, so that an
        # unticked box stays distinct from a missing parameter.
        self.env["ir.config_parameter"].sudo().set_param(
            ICP_PREFIX + "auto_sync", str(bool(self.erplibre_mobile_auto_sync))
        )
        return res

    def _check_erplibre_mobile_values(self):
        lifetime = self.erplibre_mobile_key_lifetime_days
        if not KEY_LIFETIME_BOUNDS[0] <= lifetime <= KEY_LIFETIME_BOUNDS[1]:
            raise ValidationError(
                _(
                    "The key lifetime must be between %(min)s and %(max)s days.",
                    min=KEY_LIFETIME_BOUNDS[0],
                    max=KEY_LIFETIME_BOUNDS[1],
                )
            )
        reconfirm = self.erplibre_mobile_reconfirm_days
        if not RECONFIRM_BOUNDS[0] <= reconfirm <= RECONFIRM_BOUNDS[1]:
            raise ValidationError(
                _(
                    "The re-confirmation period must be between %(min)s and "
                    "%(max)s days.",
                    min=RECONFIRM_BOUNDS[0],
                    max=RECONFIRM_BOUNDS[1],
                )
            )
        prefix = (self.erplibre_mobile_ntfy_topic_prefix or "").strip()
        if not TOPIC_PREFIX_RE.match(prefix):
            raise ValidationError(
                _(
                    "The ntfy topic prefix allows up to 32 letters, digits, "
                    "'-' or '_'."
                )
            )
        if not is_valid_ntfy_url((self.erplibre_mobile_ntfy_url or "").strip()):
            raise ValidationError(
                _("The ntfy server URL must start with http:// or https://.")
            )

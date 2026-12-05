# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import uuid
from datetime import timedelta
from urllib.parse import urlparse

from odoo import api, fields, models
from odoo.tools import str2bool

from ..const import (
    DEFAULTS,
    ICP_PREFIX,
    KEY_LIFETIME_BOUNDS,
    POLL_INTERVALS,
    RECONFIRM_BOUNDS,
    TOPIC_PREFIX_RE,
)


def is_valid_ntfy_url(url):
    """Tell whether ``url`` is empty (ntfy disabled) or an http(s) URL."""
    if not url:
        return True
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _parse_setting(key, raw):
    """Convert the stored string of setting ``key`` to its typed value.

    Return ``DEFAULTS[key]`` when ``raw`` is missing, does not parse, or
    falls outside the bounds the settings screen enforces.
    """
    default = DEFAULTS[key]
    if raw is False or raw is None:
        return default
    if isinstance(default, bool):
        return str2bool(raw, default)
    if key == "poll_interval_minutes":
        return int(raw) if raw in POLL_INTERVALS else default
    if key in ("key_lifetime_days", "reconfirm_days"):
        bounds = KEY_LIFETIME_BOUNDS if key == "key_lifetime_days" else RECONFIRM_BOUNDS
        try:
            value = int(raw)
        except ValueError:
            return default
        return value if bounds[0] <= value <= bounds[1] else default
    if key == "ntfy_topic_prefix":
        return raw if TOPIC_PREFIX_RE.match(raw) else default
    if key == "ntfy_url":
        return raw if is_valid_ntfy_url(raw) else default
    return raw


class ErplibreMobileDevice(models.Model):
    _name = "erplibre.mobile.device"
    _description = "ERPLibre mobile device"
    _order = "paired_at desc, id desc"

    name = fields.Char(required=True)
    user_id = fields.Many2one(
        "res.users", required=True, index=True, ondelete="cascade"
    )
    state = fields.Selection(
        [("pending", "Pending"), ("active", "Active"), ("revoked", "Revoked")],
        required=True,
        default="pending",
        index=True,
    )
    device_uuid = fields.Char(
        string="Device UUID",
        required=True,
        default=lambda self: str(uuid.uuid4()),
        copy=False,
    )
    paired_at = fields.Datetime()
    confirmed_at = fields.Datetime(
        help="Last time the user proved their identity for this device."
    )
    key_expiry = fields.Datetime()
    last_activity = fields.Datetime()
    revoked_at = fields.Datetime()
    phone_model = fields.Char()
    app_version = fields.Char()
    ntfy_topic = fields.Char(string="ntfy Topic")
    # res.users.apikeys is a table Odoo creates itself (_auto=False), so the
    # ORM puts no foreign key on this column: a deleted key leaves a dangling
    # id, and every reader goes through .exists().
    apikey_id = fields.Many2one("res.users.apikeys", string="API Key", readonly=True)
    code_hash = fields.Char(index=True, groups=fields.NO_ACCESS)
    code_deadline = fields.Datetime()
    hardware_hash = fields.Char(index=True, groups=fields.NO_ACCESS)
    reconfirm_deadline = fields.Datetime(compute="_compute_reconfirm_deadline")

    _sql_constraints = [
        (
            "device_uuid_unique",
            "unique(device_uuid)",
            "A device with this UUID already exists.",
        ),
    ]

    @api.depends("confirmed_at")
    def _compute_reconfirm_deadline(self):
        period = timedelta(days=self._get_pairing_settings()["reconfirm_days"])
        for device in self:
            device.reconfirm_deadline = (
                device.confirmed_at + period if device.confirmed_at else False
            )

    @api.model
    def _get_pairing_settings(self):
        """Return the module settings as typed values, keyed as ``DEFAULTS``."""
        get_param = self.env["ir.config_parameter"].sudo().get_param
        return {
            key: _parse_setting(key, get_param(ICP_PREFIX + key)) for key in DEFAULTS
        }

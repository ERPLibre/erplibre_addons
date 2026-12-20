# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import _, fields, models
from odoo.exceptions import ValidationError

from .erplibre_mobile_sync_link import (
    DETAIL_PARAM,
    PURGE_PARAM,
    RETENTION_BOUNDS,
    RETENTION_DEFAULT,
    RETENTION_PARAM,
)


class ResConfigSettings(models.TransientModel):
    """The trace settings, in the ERPLibre Mobile app of the settings.

    All are system parameters, read by ``erplibre.mobile.sync.link``:
    ``_trace_detail_enabled``, ``_trace_purge_enabled`` and
    ``_trace_retention_days``.
    """

    _inherit = "res.config.settings"

    erplibre_mobile_sync_trace_detail = fields.Boolean(
        "Detailed sync traceability",
        config_parameter=DETAIL_PARAM,
    )
    erplibre_mobile_sync_trace_purge = fields.Boolean(
        "Purge old sync exchanges",
        config_parameter=PURGE_PARAM,
    )
    erplibre_mobile_sync_trace_retention_days = fields.Integer(
        "Keep (days)",
        config_parameter=RETENTION_PARAM,
        default=RETENTION_DEFAULT,
    )

    def set_values(self):
        """Refuse a retention outside ``RETENTION_BOUNDS``, then save.

        Checked only while the purge is on: the view hides the retention
        when it is off, and ``_trace_retention_days`` replaces a value out of
        bounds whenever the purge reads it.
        """
        for settings in self:
            if not settings.erplibre_mobile_sync_trace_purge:
                continue
            days = settings.erplibre_mobile_sync_trace_retention_days
            if not RETENTION_BOUNDS[0] <= days <= RETENTION_BOUNDS[1]:
                raise ValidationError(
                    _(
                        "The exchange retention must be between %(min)s and "
                        "%(max)s days.",
                        min=RETENTION_BOUNDS[0],
                        max=RETENTION_BOUNDS[1],
                    )
                )
        return super().set_values()

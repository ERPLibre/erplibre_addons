# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models

from .erplibre_mobile_device import DROPPING_KEYS


class ResUsersApikeys(models.Model):
    _inherit = "res.users.apikeys"

    def unlink(self):
        # auth_totp.device inherits this class, so the override runs for
        # trusted browsers too, whose ids overlap API key ids: the _name guard
        # keeps it on API keys only.
        is_apikey = self._name == "res.users.apikeys"
        dropping = self.env.cr.cache.get(DROPPING_KEYS, ())
        lost_ids = [key_id for key_id in self.ids if key_id not in dropping]
        if is_apikey and lost_ids:
            # A key removed outside the module (the user's own API key list,
            # an administrator) cuts the device off for good.
            self.env["erplibre.mobile.device"].sudo().search(
                [("state", "=", "active"), ("apikey_id", "in", lost_ids)]
            ).write(
                {
                    "state": "revoked",
                    "revoked_at": fields.Datetime.now(),
                    "apikey_id": False,
                }
            )
        res = super().unlink()
        if is_apikey:
            # res.users.check caches each accepted (uid, password) per worker:
            # without clearing it, a worker that cached the removed key keeps
            # accepting it.
            self.env.registry.clear_cache()
        return res

    @api.autovacuum
    def _gc_user_apikeys(self):
        # Odoo deletes the expired keys in SQL, without the unlink above:
        # a worker that cached an expired device key would keep accepting it
        # until an unrelated cache clear.
        res = super()._gc_user_apikeys()
        self.env.registry.clear_cache()
        return res

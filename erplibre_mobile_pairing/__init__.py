# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from . import controllers
from . import models
from . import wizard


def uninstall_hook(env):
    """Remove the API key of every device before the module goes.

    The keys are rows of Odoo's own table, which the uninstallation leaves
    in place: each one would authenticate its phone until its expiry.
    """
    env["erplibre.mobile.device"].sudo().search(
        [("apikey_id", "!=", False)]
    )._drop_key()

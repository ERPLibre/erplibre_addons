# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.tests import TransactionCase


class PairingSetupMixin:
    """Users and a device factory shared by the pairing test classes.

    The test case calls ``_setup_pairing`` from its ``setUpClass``.
    """

    @classmethod
    def _setup_pairing(cls):
        users = cls.env["res.users"].with_context(no_reset_password=True)
        cls.user_a = users.create(
            {
                "name": "Pair A",
                "login": "pair_a@example.org",
                "email": "pair_a@example.org",
                "password": "Pair-A-example-1",
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.user_b = users.create(
            {
                "name": "Pair B",
                "login": "pair_b@example.org",
                "email": "pair_b@example.org",
                "password": "Pair-B-example-2",
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.user_portal = users.create(
            {
                "name": "Pair Portal",
                "login": "pair_portal@example.org",
                "email": "pair_portal@example.org",
                "groups_id": [(6, 0, [cls.env.ref("base.group_portal").id])],
            }
        )
        cls.admin = cls.env.ref("base.user_admin")
        # The login cooldown counts failures in memory, across transactions:
        # disabling it keeps one test's failed logins out of the next one.
        cls.env["ir.config_parameter"].sudo().set_param("base.login_cooldown_after", 0)

    def _device(self, user, state="active", **vals):
        """Create a device of ``user`` in sudo and return it without sudo."""
        values = {"name": "Example phone", "user_id": user.id, "state": state}
        values.update(vals)
        return self.env["erplibre.mobile.device"].sudo().create(values).sudo(False)


class PairingCommon(PairingSetupMixin, TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_pairing()

# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user

from ..hooks import uninstall_hook

GATEWAY_MENU = "erplibre_mobile_gateway.menu_erplibre_sms_root"
SEND_GROUP = "erplibre_mobile_gateway.group_erplibre_sms_send"


@tagged("post_install", "-at_install")
class TestGatewayMenu(TransactionCase):
    """The « Passerelle mobile » menu inside the ERPLibre Mobile application."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.root = cls.env.ref("erplibre_mobile_pairing.menu_erplibre_mobile_root")
        cls.gateway_menu = cls.env.ref(GATEWAY_MENU)

    def _app_children(self, user):
        """The menus ``user`` sees directly under the application root."""
        return (
            self.env["ir.ui.menu"]
            .with_user(user)
            .search([("parent_id", "=", self.root.id)])
        )

    def test_gateway_menu_inside_app(self):
        self.assertEqual(self.gateway_menu.parent_id, self.root)
        self.assertEqual(self.gateway_menu.sequence, 50)

    def test_gateway_menu_keeps_its_groups(self):
        self.assertEqual(self.gateway_menu.groups_id, self.env.ref(SEND_GROUP))

        plain = new_test_user(
            self.env, login="gateway_menu_plain@example.org", groups="base.group_user"
        )
        visible = self.env["ir.ui.menu"].with_user(plain)._visible_menu_ids()
        self.assertIn(self.root.id, visible)
        self.assertNotIn(self.gateway_menu.id, visible)
        self.assertNotIn(self.gateway_menu, self._app_children(plain))

        # A new user: the visible-menu cache is keyed on the set of groups.
        sender = new_test_user(
            self.env,
            login="gateway_menu_sender@example.org",
            groups="base.group_user," + SEND_GROUP,
        )
        visible = self.env["ir.ui.menu"].with_user(sender)._visible_menu_ids()
        self.assertIn(self.root.id, visible)
        self.assertIn(self.gateway_menu.id, visible)
        self.assertIn(self.gateway_menu, self._app_children(sender))

    def test_uninstall_hook_puts_gateway_menu_back_on_top(self):
        # The menu starts inside the application, so the hook has work to do.
        self.assertEqual(self.gateway_menu.parent_id, self.root)
        uninstall_hook(self.env)
        self.assertFalse(self.gateway_menu.parent_id)
        self.assertEqual(self.gateway_menu.sequence, 95)

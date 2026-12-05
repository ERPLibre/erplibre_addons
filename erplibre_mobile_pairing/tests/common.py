# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import time
from types import SimpleNamespace

from odoo.http import _request_stack
from odoo.tests import HttpCase, TransactionCase
from odoo.tools import DotDict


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


class IdentityCheckedMixin:
    """A request whose session passed Odoo's identity check just now.

    ``check_identity`` needs a request and reads ``identity-check-last`` in
    its session; a test removes that key from ``self.session`` to make the
    check stale. ``httprequest`` serves the address Odoo logs on key removal.
    """

    def setUp(self):
        super().setUp()
        # Read as attributes too (``session.debug``): absent keys are None.
        self.session = DotDict({"identity-check-last": time.time()})
        _request_stack.push(
            SimpleNamespace(
                session=self.session,
                env=self.env,
                httprequest=SimpleNamespace(environ={"REMOTE_ADDR": "127.0.0.1"}),
            )
        )
        self.addCleanup(_request_stack.pop)


class PairingCommon(PairingSetupMixin, TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_pairing()


class PairingHttpCase(PairingSetupMixin, HttpCase):
    """Pairing tests that reach the HTTP server: routes and XML-RPC."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_pairing()

    def setUp(self):
        super().setUp()
        # An anonymous session bound to the test database: the routes resolve
        # the database from the session cookie, as after the app's database
        # binding step.
        self.authenticate(None, None)

    def _post(self, route, payload):
        """POST ``payload`` as JSON to ``route`` and return the response."""
        return self.opener.post(self.base_url() + route, json=payload, timeout=12)

    def _post_raw(self, route, data):
        """POST the bytes ``data`` to ``route`` as a JSON body, unparsed."""
        return self.opener.post(
            self.base_url() + route,
            data=data,
            headers={"Content-Type": "application/json"},
            timeout=12,
        )

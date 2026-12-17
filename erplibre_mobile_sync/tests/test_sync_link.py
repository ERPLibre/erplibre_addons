# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon


@tagged("post_install", "-at_install")
class TestSyncLink(PairingCommon):
    """The traceability table and its ``mobile_trace`` RPC."""

    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Example partner"})
        self.device_a1 = self._device(self.user_a)
        self.device_b1 = self._device(self.user_b)

    def _trace(self, user, *entries, device=None, version="1.2.3"):
        """Call ``mobile_trace`` as ``user`` with ``entries``."""
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(user)
            .mobile_trace(
                list(entries),
                device_uuid=device.device_uuid if device else None,
                app_version=version,
            )
        )

    def _entry(
        self,
        event="send",
        res_id=None,
        uuid="example-0001",
        at="2026-01-02T03:04:05.000Z",
        model="res.partner",
    ):
        """Return one entry as the app sends it."""
        return {
            "model": model,
            "res_id": res_id,
            "client_uuid": uuid,
            "event": event,
            "at": at,
        }

    def _links(self, user=None):
        """Return the link rows ``user`` reads, every row in sudo without it."""
        links = self.env["erplibre.mobile.sync.link"]
        return (links.with_user(user) if user else links.sudo()).search([])

    def test_trace_creates_link_with_identity(self):
        self.assertEqual(
            self._trace(
                self.user_a, self._entry(res_id=self.partner.id), device=self.device_a1
            ),
            1,
        )
        link = self._links()
        self.assertEqual(len(link), 1)
        self.assertEqual(
            (link.res_model, link.res_id, link.client_uuid),
            ("res.partner", self.partner.id, "example-0001"),
        )
        self.assertEqual(link.user_id, self.user_a)
        self.assertEqual(link.device_id, self.device_a1)
        self.assertEqual(link.app_version, "1.2.3")
        self.assertEqual(link.first_sync, datetime(2026, 1, 2, 3, 4, 5))
        self.assertEqual(link.last_sync, link.first_sync)
        self.assertEqual(link.last_event, "send")
        self.assertEqual(link.event_ids.mapped("event"), ["send"])

    def test_same_link_traced_twice_is_one_row(self):
        self._trace(self.user_a, self._entry(res_id=self.partner.id))
        self._trace(
            self.user_a,
            self._entry("receive", self.partner.id, at="2026-01-03T00:00:00Z"),
        )
        link = self._links()
        self.assertEqual(len(link), 1)
        self.assertEqual(link.first_sync, datetime(2026, 1, 2, 3, 4, 5))
        self.assertEqual(link.last_sync, datetime(2026, 1, 3))
        self.assertEqual(link.last_event, "receive")
        # The creates filled event_ids in insertion order: read it back in
        # the model's _order.
        self.env.invalidate_all()
        self.assertEqual(link.event_ids.mapped("event"), ["receive", "send"])

    def test_link_unique_per_user(self):
        self._trace(self.user_a, self._entry(res_id=self.partner.id))
        self._trace(self.user_b, self._entry(res_id=self.partner.id))
        # Recordset equality ignores the order.
        self.assertEqual(self._links().mapped("user_id"), self.user_a | self.user_b)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            with self.env.cr.savepoint():
                self.env["erplibre.mobile.sync.link"].sudo().create(
                    {
                        "res_model": "res.partner",
                        "res_id": self.partner.id,
                        "client_uuid": "example-0001",
                        "user_id": self.user_a.id,
                    }
                )

    def test_log_bounded(self):
        entries = [
            self._entry(res_id=self.partner.id, at=f"2026-01-{day:02d}T00:00:00Z")
            for day in range(1, 26)
        ]
        self.assertEqual(self._trace(self.user_a, *entries), 25)
        events = self._links().event_ids
        self.assertEqual(len(events), 20)  # LOG_LIMIT
        self.assertEqual(min(events.mapped("date")), datetime(2026, 1, 6))
        # The row keeps the first sync.
        self.assertEqual(self._links().first_sync, datetime(2026, 1, 1))

    def test_other_users_device_ignored(self):
        self._trace(
            self.user_a, self._entry(res_id=self.partner.id), device=self.device_b1
        )
        self.assertFalse(self._links().device_id)
        revoked = self._device(self.user_a, state="revoked")
        self._trace(self.user_a, self._entry(res_id=self.partner.id), device=revoked)
        self.assertFalse(self._links().device_id)

    def test_unreadable_record_skipped(self):
        hidden = self.env["ir.config_parameter"].sudo().search([], limit=1)
        self.assertEqual(
            self._trace(
                self.user_a, self._entry(model="ir.config_parameter", res_id=hidden.id)
            ),
            0,
        )
        self.assertEqual(
            self._trace(self.user_a, self._entry(model="x.unknown.model", res_id=1)),
            0,
        )
        self.assertEqual(self._trace(self.user_a, self._entry(res_id=10**9)), 0)
        # An abstract model has no table: it is skipped, never queried.
        self.assertEqual(
            self._trace(self.user_a, self._entry(model="base", res_id=1)), 0
        )
        self.assertFalse(self._links())

    def test_invalid_entries_skipped(self):
        pid = self.partner.id
        bad = [
            None,
            "x",
            self._entry("edit", pid),
            self._entry(res_id=True),
            self._entry(res_id=str(pid)),
            self._entry(res_id=pid, uuid="has space"),
            self._entry(res_id=pid, uuid="a" * 65),
            self._entry(res_id=pid, uuid="example-0001\n"),
        ]
        self.assertEqual(self._trace(self.user_a, *bad), 0)
        self.assertEqual(
            self.env["erplibre.mobile.sync.link"]
            .with_user(self.user_a)
            .mobile_trace("x"),
            0,
        )
        self.assertFalse(self._links())

    def test_delete_updates_existing_only(self):
        self.assertEqual(
            self._trace(self.user_a, self._entry("delete", self.partner.id)), 0
        )
        self.assertFalse(self._links())
        self._trace(self.user_a, self._entry(res_id=self.partner.id))
        self.partner.unlink()
        self.assertEqual(
            self._trace(
                self.user_a,
                self._entry("delete", self.partner.id, at="2026-01-05T00:00:00Z"),
            ),
            1,
        )
        self.assertEqual(self._links().last_event, "delete")

    def test_rules_own_lines(self):
        self._trace(self.user_a, self._entry(res_id=self.partner.id))
        self.assertEqual(len(self._links(self.user_a)), 1)
        self.assertFalse(self._links(self.user_b))
        self.assertFalse(
            self.env["erplibre.mobile.sync.link.event"]
            .with_user(self.user_b)
            .search([])
        )
        # The trace filled the shared cache in sudo: each read below goes
        # through the rules.
        self.env.invalidate_all()
        self.assertEqual(
            self.env["erplibre.mobile.sync.link.event"]
            .with_user(self.user_a)
            .search([])
            .mapped("event"),
            ["send"],
        )
        self.assertEqual(len(self._links(self.admin)), 1)
        with self.assertRaises(AccessError):
            self._links(self.user_a).write({"client_uuid": "example-0002"})
        with self.assertRaises(AccessError):
            self._links(self.user_a).unlink()
        # The administrator reads and deletes the rows of every user.
        events = self.env["erplibre.mobile.sync.link.event"]
        events.with_user(self.admin).search([]).unlink()
        self.assertFalse(events.sudo().search([]))
        self._links(self.admin).unlink()
        self.assertFalse(self._links())

    def test_portal_user_records_nothing(self):
        self.assertEqual(
            self._trace(self.user_portal, self._entry(res_id=self.partner.id)), 0
        )
        self.assertFalse(self._links())

    def test_future_date_and_long_version(self):
        before = fields.Datetime.now()
        self._trace(
            self.user_a,
            self._entry(res_id=self.partner.id, at="2999-01-01T00:00:00Z"),
            version="v" * 33,
        )
        link = self._links()
        self.assertLessEqual(link.last_sync, fields.Datetime.now())
        self.assertGreaterEqual(link.last_sync, before)
        self.assertFalse(link.app_version)

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        strings = (
            self.env["erplibre.mobile.sync.link"]
            .with_context(lang="fr_CA")
            .fields_get(["client_uuid", "last_event"], ["string"])
        )
        self.assertEqual(strings["client_uuid"]["string"], "Identifiant de la note")
        self.assertEqual(strings["last_event"]["string"], "Dernier échange")
        menu = self.env.ref("erplibre_mobile_sync.menu_erplibre_mobile_sync_link")
        self.assertEqual(
            menu.with_context(lang="fr_CA").name, "Liens de synchro mobile"
        )

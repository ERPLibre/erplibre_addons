# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import datetime

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

# The paragraph the app writes its client marker in, hidden by Odoo.
MARKER = '<p class="d-none"><small>erplibre-mobile:%s</small></p>'
FORM = "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_form_history"


@tagged("post_install", "-at_install")
class TestExchangeHistory(PairingCommon):
    """The before/after of an exchange, on a model without html history."""

    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Example partner"})
        self._trace("receive", "2026-01-02T02:30:00Z")
        self._trace("send", "2026-01-02T03:04:05Z")

    def _trace(self, event, at):
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(self.user_a)
            .mobile_trace(
                [
                    {
                        "model": "res.partner",
                        "res_id": self.partner.id,
                        "client_uuid": "example-0001",
                        "event": event,
                        "at": at,
                    }
                ]
            )
        )

    def _exchange(self, event, date=None):
        """Return user A's exchange ``event``, the newest or the one at ``date``."""
        self.env.invalidate_all()
        domain = [("event", "=", event)]
        if date:
            domain.append(("date", "=", date))
        return (
            self.env["erplibre.mobile.sync.link.event"]
            .with_user(self.user_a)
            .search(domain, limit=1)
        )

    def test_history_window(self):
        self.assertEqual(
            self._exchange("send")._history_window(),
            (datetime(2026, 1, 2, 2, 59, 5), datetime(2026, 1, 2, 3, 9, 5)),
        )
        self.assertEqual(
            self._exchange("receive")._history_window(),
            (datetime(2026, 1, 2, 2, 25), datetime(2026, 1, 2, 2, 35)),
        )
        self._trace("receive", "2026-01-02T03:20:00Z")
        second = self._exchange("receive", datetime(2026, 1, 2, 3, 20))
        self.assertEqual(
            second._history_window(),
            (datetime(2026, 1, 2, 3, 4, 5), datetime(2026, 1, 2, 3, 25)),
        )

    def test_history_windows_of_a_link_never_overlap(self):
        # A second send 3 minutes after the first: the two windows meet
        # halfway between them, neither reaching into the other.
        self._trace("send", "2026-01-02T03:07:05Z")
        first = self._exchange("send", datetime(2026, 1, 2, 3, 4, 5))
        second = self._exchange("send", datetime(2026, 1, 2, 3, 7, 5))
        self.assertEqual(
            first._history_window(),
            (datetime(2026, 1, 2, 2, 59, 5), datetime(2026, 1, 2, 3, 5, 35)),
        )
        self.assertEqual(
            second._history_window(),
            (datetime(2026, 1, 2, 3, 5, 35), datetime(2026, 1, 2, 3, 12, 5)),
        )
        # A receive keeps its rule: it starts at the previous exchange; the
        # send before it ends there.
        self._trace("receive", "2026-01-02T03:10:00Z")
        receive = self._exchange("receive", datetime(2026, 1, 2, 3, 10))
        self.assertEqual(
            receive._history_window(),
            (datetime(2026, 1, 2, 3, 7, 5), datetime(2026, 1, 2, 3, 15)),
        )
        self.assertEqual(
            second._history_window(),
            (datetime(2026, 1, 2, 3, 5, 35), datetime(2026, 1, 2, 3, 7, 5)),
        )
        # A send 4 minutes after the receive meets it halfway as well.
        self._trace("send", "2026-01-02T03:14:00Z")
        self.assertEqual(
            self._exchange("send", datetime(2026, 1, 2, 3, 14))._history_window(),
            (datetime(2026, 1, 2, 3, 12), datetime(2026, 1, 2, 3, 19)),
        )
        self.assertEqual(
            receive._history_window(),
            (datetime(2026, 1, 2, 3, 7, 5), datetime(2026, 1, 2, 3, 12)),
        )
        # The first receive, far from the send after it, is unchanged.
        self.assertEqual(
            self._exchange("receive", datetime(2026, 1, 2, 2, 30))._history_window(),
            (datetime(2026, 1, 2, 2, 25), datetime(2026, 1, 2, 2, 35)),
        )

    def test_partner_history_unavailable(self):
        self.assertIsNone(
            self.env["erplibre.mobile.sync.link.event"]._history_start("res.partner")
        )
        send = self._exchange("send")
        parts = send._history_parts()
        self.assertIsNone(parts["description"])
        self.assertEqual(parts["tracking"], [])
        self.assertIn("History unavailable", send.history_html)

    def _render(self, description, tracking=()):
        """Render, on user A's send, parts holding ``description`` and the
        ``(field, old, new)`` of ``tracking``."""
        return self._exchange("send")._render_history(
            {
                "description": description,
                "tracking": [
                    {"field": field, "old": old, "new": new}
                    for field, old, new in tracking
                ],
            }
        )

    def test_identical_description_hidden(self):
        html = self._render(
            [{"field": "Description", "before": "<p>One</p>", "after": "<p>One</p>"}],
            [("Title", "Example", "Example renamed")],
        )
        self.assertNotIn("Description", html)
        self.assertNotIn("No visible change", html)
        self.assertIn("Example renamed", html)

    def test_marker_and_layout_change_hidden(self):
        before = "<p>One</p>" + MARKER % "example-0001"
        after = "<p>One </p>\n  " + MARKER % "example-0002"
        html = self._render(
            [{"field": "Description", "before": before, "after": after}],
            [("Title", "Example", "Example"), ("Tags", False, "")],
        )
        self.assertNotIn("Description", html)
        self.assertNotIn("Tracked fields", html)
        self.assertNotIn("Example", html)
        self.assertIn("No visible change in this window.", html)

    def test_changed_description_shown(self):
        before = "<p>One</p>" + MARKER % "example-0001"
        after = "<p>One</p><p>Two</p>" + MARKER % "example-0001"
        html = self._render(
            [
                {"field": "Description", "before": before, "after": after},
                {"field": "Notes", "before": "<p>Same</p>", "after": "<p>Same</p>"},
            ]
        )
        self.assertIn("<h5>Description</h5>", html)
        self.assertIn("Two", html)
        self.assertNotIn("Notes", html)
        self.assertIn("No tracked field changed.", html)
        self.assertNotIn("No visible change", html)

    def test_nothing_changed_single_line(self):
        html = self._render([], [("Title", "Example", "Example")])
        self.assertIn("No visible change in this window.", html)
        self.assertNotIn("Tracked fields", html)
        self.assertNotIn("<h5>", html)
        self.assertIn("halfway", html)

    def test_unavailable_history_kept(self):
        html = self._render(None, [("Title", "Example", "Example")])
        self.assertIn("History unavailable", html)
        self.assertIn("No tracked field changed.", html)
        self.assertNotIn("No visible change", html)

    def test_history_refused_for_deleted_record(self):
        self.partner.unlink()
        send = self._exchange("send")
        self.assertIsNone(send._history_parts())
        self.assertIn("deleted or you cannot read it", send.history_html)
        with self.assertRaises(AccessError):
            send.action_view_history()

    def test_view_history_action(self):
        send = self._exchange("send")
        action = send.action_view_history()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "erplibre.mobile.sync.link.event")
        self.assertEqual(action["res_id"], send.id)
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["views"][0][0], self.env.ref(FORM).id)

    def test_views_have_history_button(self):
        for xmlid in (
            "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_list",
            "erplibre_mobile_sync.erplibre_mobile_sync_link_view_form",
        ):
            arch = etree.fromstring(self.env.ref(xmlid).arch)
            button = arch.xpath("//button[@name='action_view_history']")
            self.assertTrue(button, xmlid)
            self.assertEqual(button[0].get("invisible"), "not record_ref", xmlid)
        arch = etree.fromstring(self.env.ref(FORM).arch)
        self.assertTrue(arch.xpath("//field[@name='history_html']"))

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        send = self._exchange("send").with_context(lang="fr_CA")
        self.assertIn("Historique indisponible", send.history_html)
        self.assertIn("au début du prochain échange de cette note", send.history_html)
        self.assertIn("à mi-chemin entre le précédent échange", send.history_html)
        self.assertIn(
            "Aucun changement visible dans cette fenêtre.",
            send._render_history({"description": [], "tracking": []}),
        )

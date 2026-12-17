# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

DETAIL = "erplibre_mobile_sync.trace_detail"
CHANGES = {
    "fields": ["tags", "title"],
    "added": 2,
    "changed": 1,
    "moved": 0,
    "removed": 3,
}


@tagged("post_install", "-at_install")
class TestTraceChanges(PairingCommon):
    """The changes summary an entry carries, stored when the setting is on."""

    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Example partner"})
        self.env["ir.config_parameter"].sudo().set_param(DETAIL, "True")

    def _trace(self, *entries):
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(self.user_a)
            .mobile_trace(list(entries))
        )

    def _entry(self, event="send", changes=CHANGES, uuid="example-0001"):
        entry = {
            "model": "res.partner",
            "res_id": self.partner.id,
            "client_uuid": uuid,
            "event": event,
            "at": "2026-01-02T03:04:05Z",
        }
        if changes is not None:
            entry["changes"] = changes
        return entry

    def _event(self, uuid="example-0001", event="send"):
        return (
            self.env["erplibre.mobile.sync.link.event"]
            .sudo()
            .search(
                [("link_id.client_uuid", "=", uuid), ("event", "=", event)], limit=1
            )
        )

    def test_changes_stored_when_detail_on(self):
        self.assertEqual(self._trace(self._entry()), 1)
        ev = self._event()
        self.assertTrue(ev.has_changes)
        self.assertEqual(ev.changed_fields, "title,tags")
        self.assertEqual(
            (
                ev.paragraphs_added,
                ev.paragraphs_changed,
                ev.paragraphs_moved,
                ev.paragraphs_removed,
            ),
            (2, 1, 0, 3),
        )
        self.assertEqual(
            ev.changes_summary,
            "Title, Tags; Paragraphs: 2 added, 1 changed, 0 moved, 3 removed",
        )

    def test_receive_carries_changes_and_bound_accepted(self):
        self._trace(self._entry("receive", {**CHANGES, "fields": [], "added": 10000}))
        ev = self._event(event="receive")
        self.assertEqual(
            (ev.has_changes, ev.changed_fields, ev.paragraphs_added), (True, "", 10000)
        )

    def test_no_change_summary(self):
        self._trace(
            self._entry(
                changes={
                    "fields": [],
                    "added": 0,
                    "changed": 0,
                    "moved": 0,
                    "removed": 0,
                }
            )
        )
        self.assertEqual(self._event().changes_summary, "No change")

    def test_changes_ignored_when_detail_off(self):
        self.env["ir.config_parameter"].sudo().set_param(DETAIL, False)
        self.assertEqual(self._trace(self._entry()), 1)
        ev = self._event()
        self.assertFalse(ev.has_changes)
        self.assertFalse(ev.changed_fields)
        self.assertEqual(ev.paragraphs_added + ev.paragraphs_removed, 0)
        self.assertEqual(ev.changes_summary, "")

    def test_changes_ignored_on_delete(self):
        self._trace(self._entry(changes=None))
        self.assertEqual(self._trace(self._entry("delete")), 1)
        self.assertFalse(self._event(event="delete").has_changes)

    def test_entry_without_changes_unchanged(self):
        self.assertEqual(self._trace(self._entry(changes=None)), 1)
        self.assertFalse(self._event().has_changes)

    def test_invalid_changes_keep_the_entry(self):
        missing = dict(CHANGES)
        del missing["removed"]
        cases = [
            missing,
            {**CHANGES, "text": "Example"},
            {**CHANGES, "fields": ["body"]},
            {**CHANGES, "fields": ["title", "title"]},
            {**CHANGES, "fields": "title"},
            {**CHANGES, "fields": [["title"]]},
            {**CHANGES, "added": -1},
            {**CHANGES, "added": 10001},
            {**CHANGES, "added": True},
            {**CHANGES, "added": 1.5},
            "title",
        ]
        for index, changes in enumerate(cases):
            uuid = f"example-{index + 100:04d}"
            with self.subTest(changes=changes):
                self.assertEqual(
                    self._trace(self._entry(changes=changes, uuid=uuid)), 1
                )
                ev = self._event(uuid)
                self.assertTrue(ev)
                self.assertFalse(ev.has_changes)

    def test_exchange_list_shows_changes(self):
        view = self.env.ref(
            "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_list"
        )
        arch = etree.fromstring(view.arch)
        self.assertTrue(arch.xpath("//field[@name='changes_summary']"))

    def test_fr_ca_due_date_label(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        self._trace(
            self._entry(
                changes={
                    "fields": ["date"],
                    "added": 0,
                    "changed": 0,
                    "moved": 0,
                    "removed": 0,
                }
            )
        )
        self.assertEqual(
            self._event().with_context(lang="fr_CA").changes_summary, "Échéance"
        )

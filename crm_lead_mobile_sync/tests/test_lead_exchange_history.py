# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
from datetime import datetime, timedelta

from odoo import fields
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon


@tagged("post_install", "-at_install")
class TestLeadExchangeHistory(PairingCommon):
    """The html history of the opportunity notes, and the before/after it gives."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        salesman = cls.env.ref("sales_team.group_sale_salesman")
        (cls.user_a | cls.user_b).write({"groups_id": [(4, salesman.id)]})
        cls.manager = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Sync Manager",
                    "login": "sync_manager@example.org",
                    "email": "sync_manager@example.org",
                    "groups_id": [
                        (6, 0, [cls.env.ref("sales_team.group_sale_manager").id])
                    ],
                }
            )
        )
        # Assigned to A: a salesman reads their own leads.
        cls.lead = cls.env["crm.lead"].create(
            {"name": "Example lead", "type": "opportunity", "user_id": cls.user_a.id}
        )

    def _history_since(self, when):
        """Date the lead's html history as begun at ``when``: the
        ``create_date`` of the field's ir.model.data xmlids, the source
        ``_history_start`` reads."""
        field = self.env["ir.model.fields"]._get("crm.lead", "html_field_history")
        self.env.cr.execute(
            "UPDATE ir_model_data SET create_date = %s"
            " WHERE model = 'ir.model.fields' AND res_id = %s",
            [when, field.id],
        )
        self.env["ir.model.data"].invalidate_model(["create_date"])

    def _date_revisions(self, record, dates):
        """Give the description revisions of ``record`` the ``dates``,
        newest first: in a test every revision carries the transaction time."""
        history = record.html_field_history
        for revision, date in zip(history["description"], dates):
            revision["create_date"] = date.isoformat()
        # A pending ORM write of the history would be flushed over the SQL
        # update by the invalidation below.
        self.env.flush_all()
        self.env.cr.execute(
            f"UPDATE {record._table} SET html_field_history = %s WHERE id = %s",
            [json.dumps(history), record.id],
        )
        record.invalidate_recordset(["html_field_history"])

    def _trace_send(self, at):
        """Trace one send of the lead by user A at ``at``; return it, read as A."""
        self.env["erplibre.mobile.sync.link"].with_user(self.user_a).mobile_trace(
            [
                {
                    "model": "crm.lead",
                    "res_id": self.lead.id,
                    "client_uuid": "example-0001",
                    "event": "send",
                    "at": at,
                }
            ]
        )
        self.env.invalidate_all()
        return (
            self.env["erplibre.mobile.sync.link.event"]
            .with_user(self.user_a)
            .search([("event", "=", "send")], limit=1)
        )

    def _two_revisions(self):
        """Write the notes twice and date their revisions; return both contents."""
        lead = self.lead
        lead.write({"description": "<p>One</p><p>Two</p>"})
        v1 = lead.description
        lead.write({"description": "<p>One</p><p>Two</p><p>Three</p>"})
        v2 = lead.description
        self._date_revisions(
            lead, [datetime(2026, 1, 2, 3, 4), datetime(2026, 1, 2, 2, 0)]
        )
        return v1, v2

    def test_history_start_set_by_install(self):
        self.assertTrue(
            self.env.ref("crm_lead_mobile_sync.field_crm_lead__html_field_history")
        )
        start = self.env["erplibre.mobile.sync.link.event"]._history_start("crm.lead")
        self.assertTrue(start)
        self.assertLessEqual(start, fields.Datetime.now())
        self.lead.write({"description": "<p>One</p>"})
        send = self._trace_send(
            (start - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.assertIsNone(send._history_parts()["description"])
        self.assertIn("History unavailable", send.history_html)

    def test_lead_description_is_versioned(self):
        self.assertIn("description", self.lead._get_versioned_fields())
        self.lead.write({"description": "<p>One</p>"})
        self.assertEqual(len(self.lead.html_field_history["description"]), 1)

    def test_exchange_before_history_is_unavailable(self):
        self._history_since(datetime(2026, 1, 2, 4, 0))
        self._two_revisions()
        send = self._trace_send("2026-01-02T03:04:05Z")
        self.assertIsNone(send._history_parts()["description"])
        self.assertIn("History unavailable", send.history_html)

    def test_exchange_after_history_has_before_after(self):
        self._history_since(datetime(2026, 1, 1))
        v1, v2 = self._two_revisions()
        send = self._trace_send("2026-01-02T03:04:05Z")
        self.assertEqual(
            send._history_parts()["description"],
            [{"field": "Notes", "before": v1, "after": v2}],
        )

    def _flush_tracking(self):
        """Run the pending tracking of the transaction, as a commit does."""
        self.env.flush_all()
        self.env.cr.flush()

    def _tracked_write(self, vals, date):
        """Write ``vals`` on the lead and date at ``date`` the tracking
        message it logs, the time a real write would carry; return it.

        The pending tracking is run first: the lead of ``setUpClass`` is
        created with its tracking discarded until the next commit, which a
        test transaction never reaches.
        """
        self._flush_tracking()
        before = self.lead.message_ids
        self.lead.write(vals)
        self._flush_tracking()
        self.lead.invalidate_recordset(["message_ids"])
        message = (self.lead.message_ids - before).filtered("tracking_value_ids")
        self.assertEqual(len(message), 1)
        message.sudo().write({"date": date})
        return message

    def test_tracked_fields_keep_their_definition(self):
        name = self.env["crm.lead"]._fields["name"]
        self.assertTrue(name.tracking)
        self.assertEqual(name.compute, "_compute_name")
        self.assertTrue(name.store)
        self.assertFalse(name.readonly)
        self.assertTrue(name.required)
        self.assertTrue(self.env["crm.lead"]._fields["tag_ids"].tracking)
        self.assertTrue(self.env["crm.lead"]._fields["date_deadline"].tracking)
        partner = self.env["res.partner"].create({"name": "Example partner"})
        lead = (
            self.env["crm.lead"]
            .with_context(lang="en_US")
            .new({"partner_id": partner.id})
        )
        self.assertEqual(lead.name, "Example partner's opportunity")
        self.env["crm.lead"].get_views([(False, "form")])

    def test_lead_title_change_is_tracked_and_shown(self):
        tag = self.env["crm.tag"].create({"name": "Example tag"})
        self._tracked_write(
            {
                "name": "Example lead renamed",
                "tag_ids": [(6, 0, tag.ids)],
                "date_deadline": "2026-02-01",
            },
            datetime(2026, 1, 2, 3, 4),
        )
        send = self._trace_send("2026-01-02T03:04:05Z")
        tracking = send._history_parts()["tracking"]
        self.assertIn(
            {
                "field": "Opportunity",
                "old": "Example lead",
                "new": "Example lead renamed",
            },
            tracking,
        )
        by_field = {value["field"]: value for value in tracking}
        self.assertEqual(by_field["Tags"]["new"], "Example tag")
        self.assertTrue(by_field["Expected Closing"]["new"])
        self.assertIn("Example lead renamed", send.history_html)

    def test_unchanged_title_logs_nothing(self):
        self._flush_tracking()
        before = self.lead.message_ids.tracking_value_ids
        self.lead.write({"name": "Example lead"})
        self._flush_tracking()
        self.lead.invalidate_recordset(["message_ids"])
        self.assertEqual(self.lead.message_ids.tracking_value_ids, before)

    def test_two_sends_each_show_their_own_title_change(self):
        self._tracked_write({"name": "Example lead one"}, datetime(2026, 1, 2, 3, 0))
        first = self._trace_send("2026-01-02T03:00:05Z")
        self._tracked_write({"name": "Example lead two"}, datetime(2026, 1, 2, 3, 3))
        second = self._trace_send("2026-01-02T03:03:05Z")
        self.assertNotEqual(first, second)
        self.env.invalidate_all()
        self.assertEqual(
            first._history_parts()["tracking"],
            [
                {
                    "field": "Opportunity",
                    "old": "Example lead",
                    "new": "Example lead one",
                }
            ],
        )
        self.assertEqual(
            second._history_parts()["tracking"],
            [
                {
                    "field": "Opportunity",
                    "old": "Example lead one",
                    "new": "Example lead two",
                }
            ],
        )

    def test_two_sends_from_a_phone_clock_behind_the_server(self):
        # The phone dates each send 30 seconds before the server dates its
        # write: each send still shows its own title change.
        self._tracked_write(
            {"name": "Example lead one"}, datetime(2026, 1, 2, 3, 0, 35)
        )
        first = self._trace_send("2026-01-02T03:00:05Z")
        self._tracked_write(
            {"name": "Example lead two"}, datetime(2026, 1, 2, 3, 3, 35)
        )
        second = self._trace_send("2026-01-02T03:03:05Z")
        self.assertNotEqual(first, second)
        self.env.invalidate_all()
        self.assertEqual(
            first._history_parts()["tracking"],
            [
                {
                    "field": "Opportunity",
                    "old": "Example lead",
                    "new": "Example lead one",
                }
            ],
        )
        self.assertEqual(
            second._history_parts()["tracking"],
            [
                {
                    "field": "Opportunity",
                    "old": "Example lead one",
                    "new": "Example lead two",
                }
            ],
        )

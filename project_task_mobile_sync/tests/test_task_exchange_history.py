# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
from datetime import datetime

from odoo.exceptions import AccessError
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon


@tagged("post_install", "-at_install")
class TestTaskExchangeHistory(PairingCommon):
    """The before/after of an exchange, rebuilt from the task's history."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        project_user = cls.env.ref("project.group_project_user")
        (cls.user_a | cls.user_b).write({"groups_id": [(4, project_user.id)]})
        cls.manager = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Sync Manager",
                    "login": "sync_manager@example.org",
                    "email": "sync_manager@example.org",
                    "groups_id": [
                        (6, 0, [cls.env.ref("project.group_project_manager").id])
                    ],
                }
            )
        )
        cls.project = cls.env["project.project"].create({"name": "Example project"})
        cls.task = cls.env["project.task"].create(
            {
                "name": "Example task",
                "project_id": cls.project.id,
                "user_ids": [(6, 0, (cls.user_a | cls.user_b).ids)],
                "description": "<p>One</p>",
            }
        )

    def setUp(self):
        super().setUp()
        self._history_since(datetime(2026, 1, 1))

    def _history_since(self, when):
        """Date the task's html history as begun at ``when``: the
        ``create_date`` of the field's ir.model.data xmlids, the source
        ``_history_start`` reads."""
        field = self.env["ir.model.fields"]._get("project.task", "html_field_history")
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
        self._store_history(record, history)

    def _store_history(self, record, history):
        # A pending ORM write of the history would be flushed over the SQL
        # update by the invalidation below.
        self.env.flush_all()
        self.env.cr.execute(
            f"UPDATE {record._table} SET html_field_history = %s WHERE id = %s",
            [json.dumps(history), record.id],
        )
        record.invalidate_recordset(["html_field_history"])

    def _trace(self, event, at, task=None):
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(self.user_a)
            .mobile_trace(
                [
                    {
                        "model": "project.task",
                        "res_id": (task or self.task).id,
                        "client_uuid": "example-0001",
                        "event": event,
                        "at": at,
                    }
                ]
            )
        )

    def _exchange(self, event):
        """Return user A's newest exchange ``event``, read as A."""
        self.env.invalidate_all()
        return (
            self.env["erplibre.mobile.sync.link.event"]
            .with_user(self.user_a)
            .search([("event", "=", event)], limit=1)
        )

    def _two_revisions(self):
        """Write the description twice, date its revisions, trace A's
        receive and send; return the two written contents."""
        task = self.task
        task.write({"description": "<p>One</p><p>Two</p>"})
        v1 = task.description
        task.write({"description": "<p>One</p><p>Two</p><p>Three</p>"})
        v2 = task.description
        self._date_revisions(
            task, [datetime(2026, 1, 2, 3, 4), datetime(2026, 1, 2, 2, 0)]
        )
        self._trace("receive", "2026-01-02T02:30:00Z")
        self._trace("send", "2026-01-02T03:04:05Z")
        return v1, v2

    def test_send_shows_description_before_and_after(self):
        v1, v2 = self._two_revisions()
        send = self._exchange("send")
        self.assertEqual(
            send._history_parts()["description"],
            [{"field": "Description", "before": v1, "after": v2}],
        )
        for text in ("Before", "After", "Three"):
            self.assertIn(text, send.history_html)

    def test_receive_window_without_revision_is_unchanged(self):
        v1, _v2 = self._two_revisions()
        receive = self._exchange("receive")
        self.assertEqual(
            receive._history_parts()["description"],
            [{"field": "Description", "before": v1, "after": v1}],
        )
        self.assertNotIn("Description", receive.history_html)
        self.assertIn("No visible change in this window.", receive.history_html)

    def test_tracking_in_window(self):
        self._two_revisions()
        self.task.write({"name": "Example task renamed"})
        self.env.flush_all()
        self.env.cr.flush()
        message = self.task.message_ids.filtered("tracking_value_ids")
        message.sudo().write({"date": datetime(2026, 1, 2, 3, 5)})
        expected = {
            "field": "Title",
            "old": "Example task",
            "new": "Example task renamed",
        }
        self.assertIn(expected, self._exchange("send")._history_parts()["tracking"])
        self.assertNotIn(
            expected, self._exchange("receive")._history_parts()["tracking"]
        )

    def test_missing_history_start_is_unavailable(self):
        self._two_revisions()
        self._history_since(None)
        send = self._exchange("send")
        self.assertIsNone(send._history_parts()["description"])
        self.assertIn("History unavailable", send.history_html)

    def test_truncated_history_is_unavailable(self):
        self._two_revisions()
        history = self.task.html_field_history
        history["description"] = history["description"][:1]
        self.assertEqual(history["description"][0]["revision_id"], 2)
        self._store_history(self.task, history)
        send = self._exchange("send")
        self.assertIsNone(send._history_parts()["description"])

    def test_history_refused_when_unreadable(self):
        private = self.env["project.task"].create(
            {"name": "Example private task", "user_ids": [(6, 0, self.user_a.ids)]}
        )
        self._trace("send", "2026-01-02T03:04:05Z", task=private)
        # A follower of a task reads it: A is unsubscribed as well.
        private.sudo().write({"user_ids": [(6, 0, self.user_b.ids)]})
        private.sudo().message_unsubscribe(partner_ids=self.user_a.partner_id.ids)
        self.env.invalidate_all()
        self.assertFalse(private.with_user(self.user_a).has_access("read"))
        send = self._exchange("send")
        self.assertIsNone(send._history_parts())
        self.assertNotIn("Example private task", send.history_html)
        with self.assertRaises(AccessError):
            send.action_view_history()

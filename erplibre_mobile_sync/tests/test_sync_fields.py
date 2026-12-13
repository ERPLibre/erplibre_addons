# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

from ..sync_models import SYNC_MODELS
from .common import SyncCommon


@tagged("post_install", "-at_install")
class TestTaskSyncFields(SyncCommon):
    def _entry(self, **vals):
        """Return a ``project.task`` entry: every task, owned by assignees."""
        entry = {"domain": [], "owners": ["user_ids"]}
        entry.update(vals)
        return entry

    def _written(self, note, vals, user=None):
        """Write ``vals`` on the committed ``note``; return the URLs posted."""
        self._commit()
        self.post.reset_mock()
        note.with_user(user or self.user_a).write(vals)
        self._commit()
        return self._urls()

    def test_write_outside_fields_does_not_signal(self):
        note = self._note(self.user_a)
        self.assertNotIn("sequence", SYNC_MODELS["project.task"]["fields"])
        self.assertEqual(self._written(note, {"sequence": 5}), [])

    def test_write_inside_fields_signals(self):
        note = self._note(self.user_a)
        self.assertEqual(self._written(note, {"priority": "1"}), self._expected_a())

    def test_domain_field_always_triggers(self):
        note = self._note(self.user_a)
        project = self.env["project.project"].create({"name": "Example project"})
        # The domain names a field that ``fields`` omits: leaving the domain
        # still wakes the former owners.
        with patch.dict(
            SYNC_MODELS,
            {
                "project.task": self._entry(
                    domain=[("project_id", "=", False)], fields=["name"]
                )
            },
        ):
            urls = self._written(note, {"project_id": project.id})
        self.assertEqual(urls, self._expected_a())
        other = self._note(self.user_a)
        with patch.dict(
            SYNC_MODELS,
            {"project.task": self._entry(domain=[("priority", "=", "0")], fields=[])},
        ):
            urls = self._written(other, {"priority": "1"})
        self.assertEqual(urls, self._expected_a())

    def test_owner_field_always_triggers(self):
        note = self._note(self.user_a)
        with patch.dict(SYNC_MODELS, {"project.task": self._entry(fields=["name"])}):
            urls = self._written(note, {"user_ids": [Command.link(self.user_b.id)]})
        self.assertEqual(urls, sorted(self._expected_a() + self._expected_b()))

    def test_absent_field_in_fields_ignored(self):
        note = self._note(self.user_a)
        with patch.dict(
            SYNC_MODELS,
            {"project.task": self._entry(fields=["name", "x_absent_example"])},
        ):
            urls = self._written(note, {"name": "Other example"})
        self.assertEqual(urls, self._expected_a())

    def test_owners_method_used(self):
        note = self._note(
            self.user_a, user_ids=[Command.set((self.user_a | self.user_b).ids)]
        )
        task_model = type(self.env["project.task"])
        # The method returns the writer only: user_b, also an assignee, must
        # not be reached through ``owners``.
        with (
            patch.object(
                task_model,
                "_x_example_owners",
                lambda records: records.env.user,
                create=True,
            ),
            patch.dict(
                SYNC_MODELS,
                {"project.task": self._entry(owners_method="_x_example_owners")},
            ),
        ):
            urls = self._written(note, {"name": "Other example"})
        self.assertEqual(urls, self._expected_a())

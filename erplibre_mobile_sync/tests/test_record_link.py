# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import SyncCommon


@tagged("post_install", "-at_install")
class TestRecordLink(SyncCommon):
    """The Record column and the Open record action, for a reader only."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A task without project stays private to its assignees, even for an
        # administrator: the tasks of these tests belong to a project only
        # its followers see, which a project manager reads whole.
        cls.project = cls.env["project.project"].create(
            {"name": "Example project", "privacy_visibility": "followers"}
        )

    def _task(self):
        """Return a task of ``project`` assigned to user A, who reads it."""
        return self.env["project.task"].create(
            {
                "name": "Example task",
                "project_id": self.project.id,
                "user_ids": [Command.set(self.user_a.ids)],
            }
        )

    def _trace(self, user, record, uuid="example-0001"):
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(user)
            .mobile_trace(
                [
                    {
                        "model": record._name,
                        "res_id": record.id,
                        "client_uuid": uuid,
                        "event": "send",
                        "at": "2026-01-02T03:04:05Z",
                    }
                ]
            )
        )

    def _take_away(self, task):
        """Reassign ``task`` to user B, out of user A's reach.

        A neither follows the project nor stays assigned; a follower of a
        task reads it, so A is unsubscribed from the task as well.
        """
        task.sudo().write({"user_ids": [Command.set(self.user_b.ids)]})
        task.sudo().message_unsubscribe(partner_ids=self.user_a.partner_id.ids)
        self.env.invalidate_all()

    def _link(self, user):
        self.env.invalidate_all()
        return self.env["erplibre.mobile.sync.link"].with_user(user).search([])

    def test_record_column_names_readable_record(self):
        task = self._task()
        self._trace(self.user_a, task)
        link = self._link(self.user_a)
        self.assertEqual(link.record_ref, task)
        self.assertEqual(link.event_ids.record_ref, task)
        self.assertEqual(self._link(self.admin).record_ref, task)

    def test_open_record_action(self):
        task = self._task()
        self._trace(self.user_a, task)
        link = self._link(self.user_a)
        expected = {
            "type": "ir.actions.act_window",
            "res_model": "project.task",
            "res_id": task.id,
            "target": "current",
        }
        for row in (link, link.event_ids):
            action = row.action_open_record()
            self.assertEqual({key: action[key] for key in expected}, expected)

    def test_record_hidden_when_unreadable(self):
        task = self._task()
        self._trace(self.user_a, task)
        self._take_away(task)
        self.assertFalse(task.with_user(self.user_a).has_access("read"))
        link = self._link(self.user_a)
        self.assertEqual(len(link), 1)  # the own row stays visible
        self.assertFalse(link.record_ref)
        self.assertFalse(link.event_ids.record_ref)
        for row in (link, link.event_ids):
            with self.assertRaises(AccessError):
                row.action_open_record()

    def test_record_hidden_when_deleted(self):
        partner = self.env["res.partner"].create({"name": "Example partner"})
        self._trace(self.user_a, partner)
        partner.unlink()
        link = self._link(self.user_a)
        self.assertFalse(link.record_ref)
        self.assertFalse(link.event_ids.record_ref)

    def test_views_show_record_and_button(self):
        for xmlid in (
            "erplibre_mobile_sync.erplibre_mobile_sync_link_view_list",
            "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_list",
            "erplibre_mobile_sync.erplibre_mobile_sync_link_view_form",
        ):
            arch = etree.fromstring(self.env.ref(xmlid).arch)
            field = arch.xpath("//field[@name='record_ref']")
            self.assertTrue(field, xmlid)
            self.assertEqual(field[0].get("widget"), "reference", xmlid)
        for xmlid in (
            "erplibre_mobile_sync.erplibre_mobile_sync_link_event_view_list",
            "erplibre_mobile_sync.erplibre_mobile_sync_link_view_form",
        ):
            arch = etree.fromstring(self.env.ref(xmlid).arch)
            button = arch.xpath("//button[@name='action_open_record']")
            self.assertEqual(button[0].get("invisible"), "not record_ref", xmlid)

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        strings = (
            self.env["erplibre.mobile.sync.link.event"]
            .with_context(lang="fr_CA")
            .fields_get(["record_ref"], ["string"])
        )
        self.assertEqual(strings["record_ref"]["string"], "Enregistrement")

    def test_record_ref_not_shared_between_readers(self):
        task = self._task()
        self._trace(self.user_a, task)
        self._take_away(task)
        self.assertFalse(task.with_user(self.user_a).has_access("read"))
        link = self.env["erplibre.mobile.sync.link"].sudo().search([])
        self.assertEqual(link.with_user(self.admin).record_ref, task)
        self.assertEqual(link.event_ids.with_user(self.admin).record_ref, task)
        # No invalidate_all() here on purpose: the reader's uid must key the cache.
        self.assertFalse(link.with_user(self.user_a).record_ref)
        self.assertFalse(link.event_ids.with_user(self.user_a).record_ref)

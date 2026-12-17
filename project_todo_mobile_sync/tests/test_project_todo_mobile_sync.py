# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestProjectTodoMobileSync(TransactionCase):
    """The « Mobile sync » tab of the To-do form, a task without a project."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # To-dos are open to every internal user, project group or not.
        cls.user_a = new_test_user(
            cls.env, login="todo_sync_a", groups="base.group_user"
        )
        cls.user_b = new_test_user(
            cls.env, login="todo_sync_b", groups="base.group_user"
        )
        cls.todo = cls.env["project.task"].create(
            {
                "name": "Example to-do",
                "user_ids": [Command.set((cls.user_a | cls.user_b).ids)],
            }
        )
        cls.todo_view = cls.env.ref("project_todo.project_task_view_todo_form")

    def _trace(self, user, uuid):
        """Trace one send of the to-do by ``user`` under the note ``uuid``."""
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(user)
            .mobile_trace(
                [
                    {
                        "model": "project.task",
                        "res_id": self.todo.id,
                        "client_uuid": uuid,
                        "event": "send",
                        "at": "2026-01-02T03:04:05Z",
                    }
                ]
            )
        )

    def _todo_arch(self, user, lang=None):
        tasks = self.env["project.task"].with_user(user).with_context(lang=lang)
        return etree.fromstring(tasks.get_view(self.todo_view.id, "form")["arch"])

    def test_todo_form_has_readonly_tab(self):
        page = self._todo_arch(self.user_a).xpath(
            "//notebook[@name='todo_tabs']/page[@name='mobile_sync']"
        )[0]
        self.assertEqual(page.get("string"), "Mobile sync")
        self.assertEqual(page.get("invisible"), "not mobile_sync_link_ids")
        lst = page.xpath(".//field[@name='mobile_sync_link_ids']/list")[0]
        self.assertEqual(
            (lst.get("create"), lst.get("edit"), lst.get("delete")), ("0", "0", "0")
        )

    def test_project_sharing_form_has_no_tab(self):
        # The portal form of a shared project inherits neither task form.
        view = self.env.ref("project.project_sharing_project_task_view_form")
        arch = self.env["project.task"].get_view(view.id, "form")["arch"]
        self.assertNotIn('name="mobile_sync"', arch)

    def test_each_assignee_reads_own_rows_on_the_todo(self):
        self.assertEqual(self._trace(self.user_a, "example-0001"), 1)
        self.assertEqual(self._trace(self.user_b, "example-0002"), 1)
        for user, uuid in (
            (self.user_a, "example-0001"),
            (self.user_b, "example-0002"),
        ):
            # Each with_user read starts from an empty cache.
            self.env.invalidate_all()
            data = self.todo.with_user(user).web_read(
                {"mobile_sync_link_ids": {"fields": {"client_uuid": {}}}}
            )
            self.assertEqual(
                [row["client_uuid"] for row in data[0]["mobile_sync_link_ids"]],
                [uuid],
            )

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["project_todo_mobile_sync"], ["fr_CA"]
        )
        page = self._todo_arch(self.user_a, lang="fr_CA").xpath(
            "//page[@name='mobile_sync']"
        )[0]
        self.assertEqual(page.get("string"), "Synchro mobile")

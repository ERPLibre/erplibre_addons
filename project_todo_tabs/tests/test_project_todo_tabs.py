# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestProjectTodoTabs(TransactionCase):
    def test_todo_form_has_one_notebook_after_description(self):
        view = self.env.ref("project_todo.project_task_view_todo_form")
        arch = etree.fromstring(
            self.env["project.task"].get_view(view.id, "form")["arch"]
        )
        notebooks = arch.xpath("//notebook[@name='todo_tabs']")
        self.assertEqual(len(notebooks), 1)
        previous = notebooks[0].getprevious()
        self.assertEqual((previous.tag, previous.get("name")), ("field", "description"))

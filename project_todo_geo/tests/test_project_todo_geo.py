# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from lxml import etree

from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged

GROUP = "geo_track.group_geo_track_user"


@tagged("post_install", "-at_install")
class TestProjectTodoGeo(TransactionCase):
    """The « Tracks » tab of the To-do form, a task without a project."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # To-dos are open to every internal user, project group or not.
        cls.member = new_test_user(
            cls.env, login="todo_geo_member", groups=f"base.group_user,{GROUP}"
        )
        cls.outsider = new_test_user(
            cls.env, login="todo_geo_outsider", groups="base.group_user"
        )
        cls.track = cls.env["geo.track"].create(
            {
                "name": "Example track",
                "geometry_lonlat": json.dumps(
                    {"type": "MultiLineString", "coordinates": [[[0, 0], [1, 1]]]}
                ),
            }
        )
        cls.todo = cls.env["project.task"].create(
            {
                "name": "Example to-do",
                "user_ids": [Command.set((cls.member | cls.outsider).ids)],
                "geo_track_ids": [Command.link(cls.track.id)],
            }
        )
        cls.todo_view = cls.env.ref("project_todo.project_task_view_todo_form")

    def _todo_arch(self, user, lang=None):
        tasks = self.env["project.task"].with_user(user).with_context(lang=lang)
        return etree.fromstring(tasks.get_view(self.todo_view.id, "form")["arch"])

    def test_group_member_sees_tab_and_tracks(self):
        page = self._todo_arch(self.member).xpath(
            "//notebook[@name='todo_tabs']/page[@name='geo_tracks']"
        )[0]
        self.assertEqual(page.get("invisible"), "not geo_track_ids")
        self.assertTrue(page.xpath(".//button[@name='action_view_geo_tracks']"))
        self.assertTrue(page.xpath(".//field[@name='geo_track_ids']/list"))
        self.env.invalidate_all()
        data = self.todo.with_user(self.member).web_read(
            {"geo_track_ids": {"fields": {"name": {}}}}
        )
        self.assertEqual(
            [row["name"] for row in data[0]["geo_track_ids"]], ["Example track"]
        )
        action = self.todo.with_user(self.member).action_view_geo_tracks()
        self.assertEqual(action["domain"], [("id", "in", self.track.ids)])

    def test_user_outside_group_has_no_tab(self):
        arch = self._todo_arch(self.outsider)
        self.assertFalse(arch.xpath("//page[@name='geo_tracks']"))
        self.assertFalse(arch.xpath("//field[@name='geo_track_ids']"))
        self.env.invalidate_all()
        self.assertEqual(
            self.todo.with_user(self.outsider).web_read({"name": {}})[0]["name"],
            "Example to-do",
        )

    def test_project_sharing_form_has_no_tab(self):
        # The portal form of a shared project inherits neither task form.
        view = self.env.ref("project.project_sharing_project_task_view_form")
        arch = self.env["project.task"].get_view(view.id, "form")["arch"]
        self.assertNotIn('name="geo_tracks"', arch)

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(["project_todo_geo"], ["fr_CA"])
        page = self._todo_arch(self.member, lang="fr_CA").xpath(
            "//page[@name='geo_tracks']"
        )[0]
        self.assertEqual(page.get("string"), "Traces")
        button = page.xpath(".//button[@name='action_view_geo_tracks']")[0]
        self.assertEqual(button.get("string"), "Voir sur la carte")

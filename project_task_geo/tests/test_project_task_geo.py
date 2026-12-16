# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user

LINE = json.dumps({"type": "MultiLineString", "coordinates": [[[0, 0], [1, 1]]]})


@tagged("post_install", "-at_install")
class TestProjectTaskGeo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        project = cls.env["project.project"].create({"name": "Project"})
        cls.task = cls.env["project.task"].create(
            {"name": "Task", "project_id": project.id}
        )
        cls.track = cls.env["geo.track"].create(
            {
                "name": "Track",
                "geometry_lonlat": json.dumps(
                    {"type": "MultiLineString", "coordinates": [[[0, 0], [1, 1]]]}
                ),
            }
        )

    def _link(self):
        self.task.write({"geo_track_ids": [(4, self.track.id)]})

    def test_task_link_is_mutual(self):
        self._link()
        self.assertEqual(self.track.task_ids, self.task)

    def test_unlink_orphans_keeps_linked(self):
        self._link()
        self.assertEqual(self.track.unlink_orphans(), [])
        self.assertTrue(self.track.exists())

    def test_unlink_orphans_after_detach(self):
        self._link()
        self.task.write({"geo_track_ids": [(3, self.track.id)]})
        self.assertEqual(self.track.unlink_orphans(), [self.track.id])
        self.assertFalse(self.track.exists())

    def test_archived_task_still_holds_track(self):
        self._link()
        self.task.active = False
        self.assertEqual(self.track.unlink_orphans(), [])
        self.assertTrue(self.track.exists())

    def test_fields_get_exposes_geo_track_ids(self):
        description = self.env["project.task"].fields_get(["geo_track_ids"])
        self.assertEqual(description["geo_track_ids"]["type"], "many2many")
        self.assertEqual(description["geo_track_ids"]["relation"], "geo.track")

    def test_form_has_tracks_tab(self):
        arch = self.env["project.task"].get_view(view_type="form")["arch"]
        self.assertIn('name="geo_tracks"', arch)

    def test_action_view_geo_tracks(self):
        self._link()
        action = self.task.action_view_geo_tracks()
        self.assertEqual(action["res_model"], "geo.track")
        self.assertEqual(action["domain"], [("id", "in", self.task.geo_track_ids.ids)])

    def test_task_copy_does_not_share_tracks(self):
        self._link()
        copy = self.task.copy()
        self.assertFalse(copy.geo_track_ids)
        self.assertEqual(self.track.task_ids, self.task)

    def test_track_copy_is_not_linked_to_tasks(self):
        self._link()
        copy = self.track.copy()
        self.assertFalse(copy.task_ids)
        self.assertEqual(self.task.geo_track_ids, self.track)

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(["project_task_geo"], ["fr_CA"])
        menu = self.env.ref("project_task_geo.menu_geo_track_project")
        self.assertEqual(menu.with_context(lang="fr_CA").name, "Traces GPS")
        records_fr = self.env["project.task"].with_context(lang="fr_CA")
        strings = records_fr.fields_get(["geo_track_ids"], ["string"])
        self.assertEqual(strings["geo_track_ids"]["string"], "Traces GPS")
        arch = etree.fromstring(records_fr.get_view(view_type="form")["arch"])
        page = arch.xpath("//page[@name='geo_tracks']")[0]
        self.assertEqual(page.get("string"), "Traces")
        button = page.xpath(".//button[@name='action_view_geo_tracks']")[0]
        self.assertEqual(button.get("string"), "Voir sur la carte")


@tagged("post_install", "-at_install")
class TestProjectTaskGeoAccess(TransactionCase):
    """Who reads the tracks of a task: their author, and a project manager
    for the tasks that manager can read."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.author = new_test_user(
            cls.env,
            login="task_geo_author@example.org",
            groups="project.group_project_user",
        )
        cls.colleague = new_test_user(
            cls.env,
            login="task_geo_colleague@example.org",
            groups="project.group_project_user",
        )
        cls.manager = new_test_user(
            cls.env,
            login="task_geo_manager@example.org",
            groups="project.group_project_manager",
        )
        cls.project = cls.env["project.project"].create(
            {
                "name": "Example project",
                "privacy_visibility": "employees",
                "company_id": cls.env.company.id,
            }
        )
        cls.task = cls.env["project.task"].create(
            {"name": "Example task", "project_id": cls.project.id}
        )
        cls.track = cls._track_of(cls.author, "Author track")
        cls.task.write({"geo_track_ids": [Command.link(cls.track.id)]})

    @classmethod
    def _track_of(cls, user, name):
        return (
            cls.env["geo.track"]
            .with_user(user)
            .create({"name": name, "geometry_lonlat": LINE})
        )

    def _task_track_ids(self, task, user):
        self.env.invalidate_all()
        values = task.with_user(user).web_read(
            {"geo_track_ids": {"fields": {"name": {}}}}
        )
        return [line["id"] for line in values[0]["geo_track_ids"]]

    def _assert_hidden_from(self, track, user):
        self.env.invalidate_all()
        tracks = self.env["geo.track"].with_user(user)
        self.assertFalse(tracks.search([("id", "=", track.id)]))
        self.assertFalse(tracks.search_read([("id", "=", track.id)], ["name"]))
        with self.assertRaises(AccessError):
            track.with_user(user).read(["name"])
        self.assertFalse(track.with_user(user).has_access("read"))
        self.env.invalidate_all()
        self.assertEqual(
            track.with_user(self.author).read(["name"])[0]["name"], track.name
        )

    def test_project_manager_reads_tracks_of_readable_task(self):
        self.assertEqual(self._task_track_ids(self.task, self.manager), [self.track.id])
        self.env.invalidate_all()
        as_manager = self.track.with_user(self.manager)
        self.assertEqual(as_manager.read(["name"])[0]["name"], "Author track")
        with self.assertRaises(AccessError):
            as_manager.write({"name": "Renamed"})

    def test_colleague_reads_only_own_tracks_on_task(self):
        self.env.invalidate_all()
        self.assertFalse(self.task.with_user(self.colleague).geo_track_ids)
        own = self._track_of(self.colleague, "Colleague track")
        self.task.write({"geo_track_ids": [Command.link(own.id)]})
        self.env.invalidate_all()
        self.assertEqual(self.task.with_user(self.colleague).geo_track_ids, own)
        self.assertEqual(self._task_track_ids(self.task, self.colleague), [own.id])

    def test_manager_sees_no_track_of_private_task_he_cannot_read(self):
        private = self.env["project.task"].create(
            {"name": "Private task", "user_ids": [Command.set(self.author.ids)]}
        )
        track = self._track_of(self.author, "Private track")
        private.write({"geo_track_ids": [Command.link(track.id)]})
        self.env.invalidate_all()
        self.assertFalse(private.with_user(self.manager).has_access("read"))
        self._assert_hidden_from(track, self.manager)

    def test_manager_of_other_company_sees_no_task_track(self):
        company_b = self.env["res.company"].create({"name": "Example company B"})
        manager_b = new_test_user(
            self.env,
            login="task_geo_manager_b@example.org",
            groups="project.group_project_manager",
            company_id=company_b.id,
            company_ids=[Command.set(company_b.ids)],
        )
        self.env.invalidate_all()
        self.assertFalse(self.task.with_user(manager_b).has_access("read"))
        self._assert_hidden_from(self.track, manager_b)

    def test_search_view_has_task_filter(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        self.assertTrue(arch.xpath("//filter[@name='with_task']"))
        self.assertTrue(arch.xpath("//field[@name='task_ids']"))

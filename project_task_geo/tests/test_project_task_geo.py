# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from lxml import etree

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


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

    def test_search_view_has_task_filter(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        self.assertTrue(arch.xpath("//filter[@name='with_task']"))
        self.assertTrue(arch.xpath("//field[@name='task_ids']"))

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

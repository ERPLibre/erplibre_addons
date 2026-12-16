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
class TestCrmLeadGeo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lead = cls.env["crm.lead"].create(
            {"name": "Opportunity", "type": "opportunity"}
        )
        cls.track = cls._create_track("Track")

    @classmethod
    def _create_track(cls, name):
        return cls.env["geo.track"].create(
            {
                "name": name,
                "geometry_lonlat": json.dumps(
                    {"type": "MultiLineString", "coordinates": [[[0, 0], [1, 1]]]}
                ),
            }
        )

    def _link(self):
        self.lead.write({"geo_track_ids": [(4, self.track.id)]})

    def test_lead_link_is_mutual(self):
        self._link()
        self.assertEqual(self.track.lead_ids, self.lead)

    def test_unlink_orphans_keeps_linked(self):
        self._link()
        self.assertEqual(self.track.unlink_orphans(), [])
        self.assertTrue(self.track.exists())

    def test_unlink_orphans_after_detach(self):
        self._link()
        self.lead.write({"geo_track_ids": [(3, self.track.id)]})
        self.assertEqual(self.track.unlink_orphans(), [self.track.id])
        self.assertFalse(self.track.exists())

    def test_archived_lead_still_holds_track(self):
        self._link()
        self.lead.active = False
        self.assertEqual(self.track.unlink_orphans(), [])
        self.assertTrue(self.track.exists())

    def test_fields_get_exposes_geo_track_ids(self):
        description = self.env["crm.lead"].fields_get(["geo_track_ids"])
        self.assertEqual(description["geo_track_ids"]["type"], "many2many")
        self.assertEqual(description["geo_track_ids"]["relation"], "geo.track")

    def test_form_has_tracks_tab(self):
        arch = self.env["crm.lead"].get_view(view_type="form")["arch"]
        self.assertIn('name="geo_tracks"', arch)

    def test_action_view_geo_tracks(self):
        self._link()
        action = self.lead.action_view_geo_tracks()
        self.assertEqual(action["res_model"], "geo.track")
        self.assertEqual(action["domain"], [("id", "in", self.lead.geo_track_ids.ids)])

    def test_lead_copy_does_not_share_tracks(self):
        self._link()
        copy = self.lead.copy()
        self.assertFalse(copy.geo_track_ids)
        self.assertEqual(self.track.lead_ids, self.lead)

    def test_track_copy_is_not_linked_to_leads(self):
        self._link()
        copy = self.track.copy()
        self.assertFalse(copy.lead_ids)
        self.assertEqual(self.lead.geo_track_ids, self.track)

    def test_merge_keeps_every_track(self):
        self._link()
        other = self.env["crm.lead"].create(
            {"name": "Other opportunity", "type": "opportunity"}
        )
        other_track = self._create_track("Other track")
        other.write({"geo_track_ids": [(4, other_track.id)]})
        head = (self.lead | other).merge_opportunity()
        self.assertEqual(head.geo_track_ids, self.track | other_track)
        self.assertEqual((self.track | other_track).unlink_orphans(), [])

    def test_shared_track_survives_one_detach(self):
        if "task_ids" not in self.env["geo.track"]._fields:
            self.skipTest("project_task_geo is not installed")
        project = self.env["project.project"].create({"name": "Project"})
        task = self.env["project.task"].create(
            {"name": "Task", "project_id": project.id}
        )
        task.write({"geo_track_ids": [(4, self.track.id)]})
        self._link()
        task.write({"geo_track_ids": [(3, self.track.id)]})
        self.assertEqual(self.track.unlink_orphans(), [])
        self.assertTrue(self.track.exists())
        self.lead.write({"geo_track_ids": [(3, self.track.id)]})
        self.assertEqual(self.track.unlink_orphans(), [self.track.id])
        self.assertFalse(self.track.exists())

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(["crm_lead_geo"], ["fr_CA"])
        menu = self.env.ref("crm_lead_geo.menu_geo_track_crm")
        self.assertEqual(menu.with_context(lang="fr_CA").name, "Traces GPS")
        records_fr = self.env["crm.lead"].with_context(lang="fr_CA")
        strings = records_fr.fields_get(["geo_track_ids"], ["string"])
        self.assertEqual(strings["geo_track_ids"]["string"], "Traces GPS")
        arch = etree.fromstring(records_fr.get_view(view_type="form")["arch"])
        page = arch.xpath("//page[@name='geo_tracks']")[0]
        self.assertEqual(page.get("string"), "Traces")
        button = page.xpath(".//button[@name='action_view_geo_tracks']")[0]
        self.assertEqual(button.get("string"), "Voir sur la carte")


@tagged("post_install", "-at_install")
class TestCrmLeadGeoAccess(TransactionCase):
    """Who reads the tracks of an opportunity: their author, and a sales
    manager for the opportunities that manager can read."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.salesman_a = new_test_user(
            cls.env,
            login="lead_geo_salesman_a@example.org",
            groups="sales_team.group_sale_salesman",
        )
        cls.salesman_b = new_test_user(
            cls.env,
            login="lead_geo_salesman_b@example.org",
            groups="sales_team.group_sale_salesman",
        )
        cls.sale_manager = new_test_user(
            cls.env,
            login="lead_geo_manager@example.org",
            groups="sales_team.group_sale_manager",
        )
        cls.lead = cls.env["crm.lead"].create(
            {"name": "Example opportunity", "type": "opportunity", "user_id": False}
        )
        cls.track_b = cls._track_of(cls.salesman_b, "Track of B")
        cls.lead.write({"geo_track_ids": [Command.link(cls.track_b.id)]})

    @classmethod
    def _track_of(cls, user, name):
        return (
            cls.env["geo.track"]
            .with_user(user)
            .create({"name": name, "geometry_lonlat": LINE})
        )

    def _lead_track_ids(self, lead, user):
        self.env.invalidate_all()
        values = lead.with_user(user).web_read(
            {"geo_track_ids": {"fields": {"name": {}}}}
        )
        return [line["id"] for line in values[0]["geo_track_ids"]]

    def test_sale_manager_reads_tracks_of_readable_lead(self):
        self.assertEqual(
            self._lead_track_ids(self.lead, self.sale_manager), [self.track_b.id]
        )
        self.env.invalidate_all()
        as_manager = self.track_b.with_user(self.sale_manager)
        self.assertEqual(as_manager.read(["name"])[0]["name"], "Track of B")
        with self.assertRaises(AccessError):
            as_manager.write({"name": "Renamed"})

    def test_salesman_reads_only_own_tracks(self):
        self.env.invalidate_all()
        self.assertTrue(self.lead.with_user(self.salesman_a).has_access("read"))
        self.assertEqual(self._lead_track_ids(self.lead, self.salesman_a), [])
        own = self._track_of(self.salesman_a, "Track of A")
        self.lead.write({"geo_track_ids": [Command.link(own.id)]})
        self.assertEqual(self._lead_track_ids(self.lead, self.salesman_a), [own.id])
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            self.track_b.with_user(self.salesman_a).read(["name"])

    def test_merge_by_salesman_keeps_colleague_track(self):
        first = self.env["crm.lead"].create(
            {
                "name": "Example opportunity 1",
                "type": "opportunity",
                "user_id": self.salesman_a.id,
            }
        )
        second = self.env["crm.lead"].create(
            {
                "name": "Example opportunity 2",
                "type": "opportunity",
                "user_id": self.salesman_a.id,
            }
        )
        track = self._track_of(self.salesman_b, "Merged track of B")
        second.write({"geo_track_ids": [Command.link(track.id)]})
        self.env.invalidate_all()
        head = (first | second).with_user(self.salesman_a).merge_opportunity()
        self.env.invalidate_all()
        self.assertIn(track, head.sudo().geo_track_ids)
        self.assertEqual(track.unlink_orphans(), [])
        self.assertTrue(track.exists())

    def test_search_view_has_lead_filter(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        self.assertTrue(arch.xpath("//filter[@name='with_lead']"))
        self.assertTrue(arch.xpath("//field[@name='lead_ids']"))

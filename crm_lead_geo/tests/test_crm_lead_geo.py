# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json

from lxml import etree

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user

GROUP = "geo_track.group_geo_track_user"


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

    def test_group_member_sees_colleague_track_in_tab(self):
        groups = f"sales_team.group_sale_salesman_all_leads,{GROUP}"
        author = new_test_user(self.env, login="geo_lead_author", groups=groups)
        member = new_test_user(self.env, login="geo_lead_member", groups=groups)
        line = self.track.geometry_lonlat
        track = (
            self.env["geo.track"]
            .with_user(author)
            .create({"name": "Colleague track", "geometry_lonlat": line})
        )
        self.lead.write({"geo_track_ids": [Command.link(track.id)]})
        self.env.invalidate_all()
        data = self.lead.with_user(member).web_read(
            {"geo_track_ids": {"fields": {"name": {}}}}
        )
        self.assertEqual(
            [row["name"] for row in data[0]["geo_track_ids"]], ["Colleague track"]
        )
        menu = self.env.ref("crm_lead_geo.menu_geo_track_crm")
        visible = self.env["ir.ui.menu"].with_user(member)._visible_menu_ids()
        self.assertIn(menu.id, visible)

    def test_salesperson_outside_group_sees_no_track(self):
        user = new_test_user(
            self.env,
            login="geo_lead_outsider",
            groups="sales_team.group_sale_salesman_all_leads",
        )
        self._link()
        self.env.invalidate_all()
        leads = self.env["crm.lead"].with_user(user)
        self.assertNotIn("geo_track_ids", leads.fields_get())
        self.assertNotIn('name="geo_tracks"', leads.get_view(view_type="form")["arch"])
        self.assertEqual(
            self.lead.with_user(user).web_read({"name": {}})[0]["name"], "Opportunity"
        )
        menu = self.env.ref("crm_lead_geo.menu_geo_track_crm")
        visible = self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()
        self.assertNotIn(menu.id, visible)

    def test_merge_by_salesperson_outside_group_keeps_tracks(self):
        user = new_test_user(
            self.env,
            login="geo_lead_merger",
            groups="sales_team.group_sale_salesman_all_leads",
        )
        self._link()
        other = self.env["crm.lead"].create(
            {"name": "Other opportunity", "type": "opportunity"}
        )
        other_track = self._create_track("Other track")
        other.write({"geo_track_ids": [Command.link(other_track.id)]})
        self.env.invalidate_all()
        head = (self.lead | other).with_user(user).merge_opportunity()
        self.assertEqual(head.sudo().geo_track_ids, self.track | other_track)
        self.assertEqual((self.track | other_track).unlink_orphans(), [])

    def test_search_view_has_lead_filter(self):
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )
        self.assertTrue(arch.xpath("//filter[@name='with_lead']"))
        self.assertTrue(arch.xpath("//field[@name='lead_ids']"))

    def test_lead_filter_leaves_my_tracks_group_whole(self):
        # The web client ORs the filters of one group, delimited by a
        # <separator> or a <field>: All tracks must follow My tracks
        # directly, With an opportunity must start a group of its own.
        arch = etree.fromstring(
            self.env["geo.track"].get_view(view_type="search")["arch"]
        )

        def element_siblings(node, preceding=False):
            siblings = node.itersiblings(preceding=preceding)
            return [e for e in siblings if isinstance(e.tag, str)]

        mine = arch.xpath("//filter[@name='mine']")[0]
        after_mine = element_siblings(mine)[0]
        self.assertEqual((after_mine.tag, after_mine.get("name")), ("filter", "all"))
        with_lead = arch.xpath("//filter[@name='with_lead']")[0]
        self.assertEqual(
            element_siblings(with_lead, preceding=True)[0].tag, "separator"
        )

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

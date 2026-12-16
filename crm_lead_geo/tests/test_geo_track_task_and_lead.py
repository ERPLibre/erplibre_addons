# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import json
import unittest

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user

LINE = json.dumps({"type": "MultiLineString", "coordinates": [[[0, 0], [1, 1]]]})


@tagged("post_install", "-at_install")
class TestGeoTrackTaskAndLead(TransactionCase):
    """A track tied to a task and to an opportunity at once.

    Each link field counts only for the manager group that grants it: the
    record a reader reads on one side does not open the track when the
    record on the side they manage is one they cannot read.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "task_ids" not in cls.env["geo.track"]._fields:
            raise unittest.SkipTest("project_task_geo is not installed")
        cls.author = new_test_user(
            cls.env, login="geo_link_author@example.org", groups="base.group_user"
        )

    def _track(self, name):
        return (
            self.env["geo.track"]
            .with_user(self.author)
            .create({"name": name, "geometry_lonlat": LINE})
        )

    def _assert_hidden_but_record_opens(self, track, user, readable):
        self.env.invalidate_all()
        tracks = self.env["geo.track"].with_user(user)
        self.assertFalse(tracks.search([("id", "=", track.id)]))
        self.assertFalse(tracks.search_read([("id", "=", track.id)], ["name"]))
        with self.assertRaises(AccessError):
            track.with_user(user).read(["name"])
        self.assertFalse(track.with_user(user).has_access("read"))
        self.env.invalidate_all()
        values = readable.with_user(user).web_read(
            {"geo_track_ids": {"fields": {"name": {}}}}
        )
        self.assertNotIn(track.id, [line["id"] for line in values[0]["geo_track_ids"]])
        self.env.invalidate_all()
        self.assertEqual(
            track.with_user(self.author).read(["name"])[0]["name"], track.name
        )

    def test_project_manager_salesman_sees_no_track_of_unreadable_task(self):
        manager = new_test_user(
            self.env,
            login="geo_link_project_manager@example.org",
            groups="project.group_project_manager,sales_team.group_sale_salesman",
        )
        private_task = self.env["project.task"].create(
            {"name": "Private task", "user_ids": [Command.set(self.author.ids)]}
        )
        lead = self.env["crm.lead"].create(
            {
                "name": "Example opportunity",
                "type": "opportunity",
                "user_id": manager.id,
            }
        )
        track = self._track("Track X")
        private_task.write({"geo_track_ids": [Command.link(track.id)]})
        lead.write({"geo_track_ids": [Command.link(track.id)]})
        self.env.invalidate_all()
        self.assertFalse(private_task.with_user(manager).has_access("read"))
        self.assertTrue(lead.with_user(manager).has_access("read"))
        self._assert_hidden_but_record_opens(track, manager, lead)

    def test_sale_manager_project_user_sees_no_track_of_unreadable_lead(self):
        sale_manager = new_test_user(
            self.env,
            login="geo_link_sale_manager@example.org",
            groups="sales_team.group_sale_manager,project.group_project_user",
            company_id=self.env.company.id,
            company_ids=[Command.set(self.env.company.ids)],
        )
        company_b = self.env["res.company"].create({"name": "Example company B"})
        lead_b = self.env["crm.lead"].create(
            {
                "name": "Example opportunity B",
                "type": "opportunity",
                "user_id": False,
                "team_id": False,
                "company_id": company_b.id,
            }
        )
        project = self.env["project.project"].create(
            {
                "name": "Example project",
                "privacy_visibility": "employees",
                "company_id": self.env.company.id,
            }
        )
        task = self.env["project.task"].create(
            {"name": "Example task", "project_id": project.id}
        )
        track = self._track("Track Y")
        lead_b.write({"geo_track_ids": [Command.link(track.id)]})
        task.write({"geo_track_ids": [Command.link(track.id)]})
        self.env.invalidate_all()
        self.assertFalse(lead_b.with_user(sale_manager).has_access("read"))
        self.assertTrue(task.with_user(sale_manager).has_access("read"))
        self._assert_hidden_but_record_opens(track, sale_manager, task)

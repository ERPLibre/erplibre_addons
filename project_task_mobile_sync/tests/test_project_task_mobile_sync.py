# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree, html

from odoo.tests import HttpCase, tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

# The signature the app writes in a record body: a paragraph Odoo web hides,
# kept in the database.
HIDDEN = '<p class="d-none"><small>erplibre-mobile:example-0001</small></p>'


@tagged("post_install", "-at_install")
class TestProjectTaskMobileSync(PairingCommon):
    """The « Mobile sync » tab of the task and who reads its rows."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        project_user = cls.env.ref("project.group_project_user")
        (cls.user_a | cls.user_b).write({"groups_id": [(4, project_user.id)]})
        cls.manager = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Sync Manager",
                    "login": "sync_manager@example.org",
                    "email": "sync_manager@example.org",
                    "groups_id": [
                        (6, 0, [cls.env.ref("project.group_project_manager").id])
                    ],
                }
            )
        )
        cls.project = cls.env["project.project"].create({"name": "Example project"})
        cls.task = cls.env["project.task"].create(
            {
                "name": "Example task",
                "project_id": cls.project.id,
                "user_ids": [(6, 0, (cls.user_a | cls.user_b).ids)],
            }
        )

    def _trace(self, user, uuid="example-0001"):
        """Trace one send of the task by ``user`` under the note ``uuid``."""
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(user)
            .mobile_trace(
                [
                    {
                        "model": "project.task",
                        "res_id": self.task.id,
                        "client_uuid": uuid,
                        "event": "send",
                        "at": "2026-01-02T03:04:05Z",
                    }
                ]
            )
        )

    def test_tab_lists_links_of_the_task(self):
        self._trace(self.user_a)
        self.env["erplibre.mobile.sync.link"].sudo().create(
            {
                "res_model": "res.partner",
                "res_id": self.task.id,
                "client_uuid": "example-0009",
                "user_id": self.user_a.id,
            }
        )
        # The sudo creates filled the shared cache: the read below goes
        # through the rules.
        self.env.invalidate_all()
        self.assertEqual(
            self.task.with_user(self.user_a).mobile_sync_link_ids.mapped("client_uuid"),
            ["example-0001"],
        )

    def test_project_manager_sees_all_task_links(self):
        self._trace(self.user_a)
        self._trace(self.user_b, "example-0002")
        # All envs of the transaction share the field cache: each with_user
        # read starts empty.
        self.env.invalidate_all()
        self.assertEqual(len(self.task.with_user(self.manager).mobile_sync_link_ids), 2)
        # Else user_b's read returns the manager's 2 cached ids.
        self.env.invalidate_all()
        self.assertEqual(
            self.task.with_user(self.user_b).mobile_sync_link_ids.mapped("client_uuid"),
            ["example-0002"],
        )
        other = (
            self.env["erplibre.mobile.sync.link"]
            .sudo()
            .create(
                {
                    "res_model": "res.partner",
                    "res_id": 1,
                    "client_uuid": "example-0009",
                    "user_id": self.user_a.id,
                }
            )
        )
        self.assertFalse(
            self.env["erplibre.mobile.sync.link"]
            .with_user(self.manager)
            .search([("id", "=", other.id)])
        )

    def test_form_has_readonly_tab(self):
        arch = etree.fromstring(
            self.env["project.task"].get_view(view_type="form")["arch"]
        )
        page = arch.xpath("//page[@name='mobile_sync']")[0]
        self.assertEqual(page.get("string"), "Mobile sync")
        lst = page.xpath(".//field[@name='mobile_sync_link_ids']/list")[0]
        self.assertEqual(
            (lst.get("create"), lst.get("edit"), lst.get("delete")), ("0", "0", "0")
        )

    def test_description_keeps_hidden_marker(self):
        self.task.write({"description": "<p>Visible line</p>" + HIDDEN})
        self.assertIn(HIDDEN, str(self.task.description))

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["project_task_mobile_sync"], ["fr_CA"]
        )
        task_fr = self.env["project.task"].with_context(lang="fr_CA")
        self.assertEqual(
            task_fr.fields_get(["mobile_sync_link_ids"], ["string"])[
                "mobile_sync_link_ids"
            ]["string"],
            "Synchro mobile",
        )
        page = etree.fromstring(task_fr.get_view(view_type="form")["arch"]).xpath(
            "//page[@name='mobile_sync']"
        )[0]
        self.assertEqual(page.get("string"), "Synchro mobile")


@tagged("post_install", "-at_install")
class TestHiddenMarkerTour(HttpCase):
    """Odoo's web editor keeps the hidden signature through an edit and save."""

    def test_editor_save_keeps_hidden_marker(self):
        project = self.env["project.project"].create({"name": "Example project"})
        task = self.env["project.task"].create(
            {
                "name": "Example task",
                "project_id": project.id,
                "description": "<p>Visible line</p>" + HIDDEN,
            }
        )
        self.start_tour(
            f"/odoo/action-project.action_view_all_task/{task.id}",
            "project_task_mobile_sync_hidden_marker",
            login="admin",
        )
        task.invalidate_recordset(["description"])
        self.assertIn("Edited in Odoo", task.description)
        self.assertIn("<small>erplibre-mobile:example-0001</small>", task.description)
        hidden = html.fromstring(f"<div>{task.description}</div>").xpath(
            "//p[contains(concat(' ', normalize-space(@class), ' '), ' d-none ')]"
            "/small/text()"
        )
        self.assertEqual(hidden, ["erplibre-mobile:example-0001"])

# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

# The signature the app writes in a record body: a paragraph Odoo web hides,
# kept in the database.
HIDDEN = '<p class="d-none"><small>erplibre-mobile:example-0001</small></p>'


@tagged("post_install", "-at_install")
class TestCrmLeadMobileSync(PairingCommon):
    """The « Mobile sync » tab of the opportunity and who reads its rows."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        salesman = cls.env.ref("sales_team.group_sale_salesman")
        (cls.user_a | cls.user_b).write({"groups_id": [(4, salesman.id)]})
        cls.manager = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Sync Manager",
                    "login": "sync_manager@example.org",
                    "email": "sync_manager@example.org",
                    "groups_id": [
                        (6, 0, [cls.env.ref("sales_team.group_sale_manager").id])
                    ],
                }
            )
        )
        # Unassigned: a salesman reads the leads of nobody.
        cls.lead = cls.env["crm.lead"].create(
            {"name": "Example lead", "type": "opportunity", "user_id": False}
        )

    def _trace(self, user, uuid="example-0001"):
        """Trace one send of the lead by ``user`` under the note ``uuid``."""
        return (
            self.env["erplibre.mobile.sync.link"]
            .with_user(user)
            .mobile_trace(
                [
                    {
                        "model": "crm.lead",
                        "res_id": self.lead.id,
                        "client_uuid": uuid,
                        "event": "send",
                        "at": "2026-01-02T03:04:05Z",
                    }
                ]
            )
        )

    def test_tab_lists_links_of_the_lead(self):
        self._trace(self.user_a)
        self.env["erplibre.mobile.sync.link"].sudo().create(
            {
                "res_model": "res.partner",
                "res_id": self.lead.id,
                "client_uuid": "example-0009",
                "user_id": self.user_a.id,
            }
        )
        # The sudo creates filled the shared cache: the read below goes
        # through the rules.
        self.env.invalidate_all()
        self.assertEqual(
            self.lead.with_user(self.user_a).mobile_sync_link_ids.mapped("client_uuid"),
            ["example-0001"],
        )

    def test_sale_manager_sees_links_of_readable_lead(self):
        self._trace(self.user_a)
        self._trace(self.user_b, "example-0002")
        # All envs of the transaction share the field cache: each with_user
        # read starts empty.
        self.env.invalidate_all()
        links = self.lead.with_user(self.manager).mobile_sync_link_ids
        self.assertEqual(len(links), 2)
        self.assertTrue(links.event_ids)
        # Else user_b's read returns the manager's 2 cached ids.
        self.env.invalidate_all()
        self.assertEqual(
            self.lead.with_user(self.user_b).mobile_sync_link_ids.mapped("client_uuid"),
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

    def test_sale_manager_sees_links_of_lost_lead(self):
        self._trace(self.user_a)
        self.lead.action_set_lost()
        self.env.invalidate_all()
        self.assertFalse(self.lead.active)
        self.assertEqual(
            len(
                self.env["erplibre.mobile.sync.link"].with_user(self.manager).search([])
            ),
            1,
        )

    def test_manager_of_other_company_sees_no_lead_link(self):
        self.lead.company_id = self.env.company
        self._trace(self.user_a)
        other = self.env["res.company"].create({"name": "Example company B"})
        manager = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Other Manager",
                    "login": "sync_manager_b@example.org",
                    "email": "sync_manager_b@example.org",
                    "company_id": other.id,
                    "company_ids": [(6, 0, other.ids)],
                    "groups_id": [
                        (6, 0, [self.env.ref("sales_team.group_sale_manager").id])
                    ],
                }
            )
        )
        self.env.invalidate_all()
        self.assertFalse(self.lead.with_user(manager).has_access("read"))
        links = self.env["erplibre.mobile.sync.link"].sudo().search([])
        self.assertEqual(len(links), 1)
        self.env.invalidate_all()
        model = self.env["erplibre.mobile.sync.link"].with_user(manager)
        self.assertFalse(model.search_read([], ["user_id", "res_id", "client_uuid"]))
        self.assertFalse(
            self.env["erplibre.mobile.sync.link.event"].with_user(manager).search([])
        )
        self.assertFalse(links.with_user(manager).has_access("read"))
        with self.assertRaises(AccessError):
            links.with_user(manager).read(["client_uuid"])

    def test_form_has_readonly_tab(self):
        arch = etree.fromstring(self.env["crm.lead"].get_view(view_type="form")["arch"])
        page = arch.xpath("//page[@name='mobile_sync']")[0]
        self.assertEqual(page.get("string"), "Mobile sync")
        lst = page.xpath(".//field[@name='mobile_sync_link_ids']/list")[0]
        self.assertEqual(
            (lst.get("create"), lst.get("edit"), lst.get("delete")), ("0", "0", "0")
        )

    def test_description_keeps_hidden_marker(self):
        self.lead.write({"description": "<p>Visible line</p>" + HIDDEN})
        self.assertIn(HIDDEN, str(self.lead.description))

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["crm_lead_mobile_sync"], ["fr_CA"]
        )
        lead_fr = self.env["crm.lead"].with_context(lang="fr_CA")
        self.assertEqual(
            lead_fr.fields_get(["mobile_sync_link_ids"], ["string"])[
                "mobile_sync_link_ids"
            ]["string"],
            "Synchro mobile",
        )
        page = etree.fromstring(lead_fr.get_view(view_type="form")["arch"]).xpath(
            "//page[@name='mobile_sync']"
        )[0]
        self.assertEqual(page.get("string"), "Synchro mobile")

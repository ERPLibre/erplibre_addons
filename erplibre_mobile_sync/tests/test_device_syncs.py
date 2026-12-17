# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

LINK = "erplibre.mobile.sync.link"
EVENT = "erplibre.mobile.sync.link.event"


@tagged("post_install", "-at_install")
class TestDeviceSyncs(PairingCommon):
    """The Syncs and Exchanges buttons of a paired device."""

    def setUp(self):
        super().setUp()
        self.partners = self.env["res.partner"].create(
            [{"name": f"Example partner {i}"} for i in range(1, 5)]
        )
        self.device_a1 = self._device(self.user_a)
        self.device_a2 = self._device(self.user_a)
        self.device_b1 = self._device(self.user_b)
        p1, p2, p3, p4 = self.partners
        self._trace(self.user_a, self.device_a1, p1, p2)
        self._trace(self.user_a, self.device_a2, p3)
        self._trace(self.user_b, self.device_b1, p4)
        # A row of user_a credited to user_b's phone, as left behind by a
        # phone that changed owner.
        self.foreign = (
            self.env[LINK]
            .sudo()
            .create(
                {
                    "res_model": "res.partner",
                    "res_id": p1.id,
                    "client_uuid": "example-foreign",
                    "user_id": self.user_a.id,
                    "device_id": self.device_b1.id,
                }
            )
        )
        self.env.invalidate_all()

    def _trace(self, user, device, *partners):
        """Trace, as ``user`` from ``device``, one send of each partner."""
        entries = [
            {
                "model": "res.partner",
                "res_id": partner.id,
                "client_uuid": f"example-{partner.id:04d}",
                "event": "send",
                "at": "2026-01-02T03:04:05Z",
            }
            for partner in partners
        ]
        self.assertEqual(
            self.env[LINK]
            .with_user(user)
            .mobile_trace(entries, device_uuid=device.device_uuid),
            len(partners),
        )

    def _counts(self, device, user):
        device = device.with_user(user)
        return device.sync_link_count, device.sync_exchange_count

    def test_counts_of_owner(self):
        self.assertEqual(self._counts(self.device_a1, self.user_a), (2, 2))
        self.assertEqual(self._counts(self.device_a2, self.user_a), (1, 1))
        # The row of user_a on user_b's phone is not user_b's to see.
        self.assertEqual(self._counts(self.device_b1, self.user_b), (1, 1))

    def test_counts_per_reader_in_one_transaction(self):
        # Same records, no invalidation between readers: each reads their
        # own figures.
        self.assertEqual(self._counts(self.device_b1, self.user_b), (1, 1))
        self.assertEqual(self._counts(self.device_b1, self.admin), (2, 1))
        self.assertEqual(self._counts(self.device_a1, self.admin), (2, 2))
        self.assertEqual(self._counts(self.device_b1, self.user_b), (1, 1))

    def test_counts_follow_rows_a_bridge_opens(self):
        # A bridge that opens the rows of res.partner to a group, by a rule
        # and _shared_record_models: user_b, in the group and reader of the
        # partner, then counts the row of user_a on their phone.
        group = self.env["res.groups"].create({"name": "Example partner managers"})
        self.user_b.write({"groups_id": [Command.link(group.id)]})
        self.env["ir.rule"].create(
            {
                "name": "Example partner links",
                "model_id": self.env["ir.model"]._get_id(LINK),
                "groups": [Command.link(group.id)],
                "domain_force": "[('res_model', '=', 'res.partner')]",
            }
        )
        self.env.invalidate_all()
        with patch.object(
            type(self.env[LINK]), "_shared_record_models", return_value=["res.partner"]
        ):
            self.assertEqual(self._counts(self.device_b1, self.user_b), (2, 1))

    def test_other_users_device_unreadable(self):
        with self.assertRaises(AccessError):
            self.device_a1.with_user(self.user_b).check_access("read")
        action = self.device_a1.with_user(self.user_b).action_open_sync_links()
        self.assertFalse(self.env[LINK].with_user(self.user_b).search(action["domain"]))

    def test_links_action(self):
        action = self.device_a1.with_user(self.user_a).action_open_sync_links()
        self.assertEqual(action["res_model"], LINK)
        self.assertEqual(action["domain"], [("device_id", "=", self.device_a1.id)])
        self.assertIn("form", action["view_mode"])
        links = self.env[LINK].with_user(self.user_a).search(action["domain"])
        self.assertEqual(len(links), 2)
        self.assertEqual(links.device_id, self.device_a1)
        self.assertEqual(len(links.event_ids), 2)
        admin_action = self.device_b1.with_user(self.admin).action_open_sync_links()
        self.assertEqual(
            self.env[LINK].with_user(self.admin).search(admin_action["domain"]),
            self.foreign
            | self.env[LINK].sudo().search([("user_id", "=", self.user_b.id)]),
        )

    def test_exchanges_action(self):
        action = self.device_a1.with_user(self.user_a).action_open_sync_exchanges()
        self.assertEqual(action["res_model"], EVENT)
        self.assertEqual(action["domain"], [("device_id", "=", self.device_a1.id)])
        self.assertEqual(
            self.env[EVENT].with_user(self.user_a).search_count(action["domain"]), 2
        )

    def test_device_columns_have_partial_index(self):
        # The counts and both actions search device_id on every device form;
        # a partial index skips the rows that lost their phone.
        for model in (LINK, EVENT):
            table = self.env[model]._table
            self.env.cr.execute(
                """
                SELECT indexdef FROM pg_indexes
                 WHERE tablename = %s AND indexname = %s
                """,
                (table, f"{table}__device_id_index"),
            )
            row = self.env.cr.fetchone()
            self.assertTrue(row, model)
            self.assertIn("WHERE (device_id IS NOT NULL)", row[0], model)

    def test_buttons_in_device_form(self):
        arch = etree.fromstring(
            self.env["erplibre.mobile.device"]
            .with_user(self.user_a)
            .get_view(view_type="form")["arch"]
        )
        for method, field in (
            ("action_open_sync_links", "sync_link_count"),
            ("action_open_sync_exchanges", "sync_exchange_count"),
        ):
            buttons = arch.xpath(
                f"//div[@name='button_box']/button[@name='{method}']"
                f"[@type='object'][contains(@class, 'oe_stat_button')]"
            )
            self.assertEqual(len(buttons), 1, method)
            self.assertTrue(
                buttons[0].xpath(f"field[@name='{field}'][@widget='statinfo']"),
                field,
            )

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        strings = (
            self.env["erplibre.mobile.device"]
            .with_context(lang="fr_CA")
            .fields_get(["sync_link_count", "sync_exchange_count"], ["string"])
        )
        self.assertEqual(strings["sync_link_count"]["string"], "Synchros")
        self.assertEqual(strings["sync_exchange_count"]["string"], "Échanges")

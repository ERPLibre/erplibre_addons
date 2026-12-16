# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

PREFIX = "erplibre_mobile_sync."
LINK = "erplibre.mobile.sync.link"
EVENT = "erplibre.mobile.sync.link.event"


@tagged("post_install", "-at_install")
class TestMobileAppSync(PairingCommon):
    """The sync links and their exchanges in the ERPLibre Mobile application."""

    def setUp(self):
        super().setUp()
        self.dash = self.env.ref("erplibre_mobile_pairing.mobile_dashboard")
        self.partners = self.env["res.partner"].create(
            [{"name": f"Example partner {i}"} for i in range(1, 5)]
        )

    def _visible(self, user):
        return self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()

    @staticmethod
    def _iso(date):
        """Return ``date`` as the app sends it, ``YYYY-MM-DDTHH:MM:SSZ``."""
        return date.strftime("%Y-%m-%dT%H:%M:%SZ")

    def _trace(self, user, partner, at):
        """Trace, as ``user``, one ``send`` of ``partner`` at ``at``."""
        entry = {
            "model": "res.partner",
            "res_id": partner.id,
            "client_uuid": f"example-{partner.id:04d}",
            "event": "send",
            "at": self._iso(at),
        }
        self.assertEqual(self.env[LINK].with_user(user).mobile_trace([entry]), 1)

    def _trace_figures(self):
        """Trace three partners for ``user_a``, one of them before today.

        ``user_b`` traces a fourth partner. Return ``user_a``'s links.
        """
        now = fields.Datetime.now()
        before_today = self.dash.with_user(self.user_a)._today_start_utc()
        p1, p2, p3, p4 = self.partners
        self._trace(self.user_a, p1, now)
        self._trace(self.user_a, p2, now)
        self._trace(self.user_a, p3, before_today - timedelta(hours=1))
        self._trace(self.user_b, p4, now)
        return self.env[LINK].sudo().search([("user_id", "=", self.user_a.id)])

    def test_sync_menus_in_app(self):
        sync = self.env.ref(PREFIX + "menu_erplibre_mobile_sync")
        self.assertEqual(
            sync.parent_id,
            self.env.ref("erplibre_mobile_pairing.menu_erplibre_mobile_root"),
        )
        visible = self._visible(self.user_a)
        for xmlid in (
            "menu_erplibre_mobile_sync_links",
            "menu_erplibre_mobile_sync_exchanges",
        ):
            self.assertIn(self.env.ref(PREFIX + xmlid).id, visible, xmlid)

    def test_sync_figures_per_user(self):
        links_a = self._trace_figures()
        self.env.invalidate_all()
        dash_a = self.dash.with_user(self.user_a)
        self.assertEqual(dash_a.sync_link_count, 3)
        self.assertEqual(dash_a.sync_exchange_today_count, 2)
        self.assertEqual(dash_a.sync_last, max(links_a.mapped("last_sync")))

        # Same record and transaction: the administrator reads every row.
        dash_admin = self.dash.with_user(self.admin)
        today = dash_admin._today_start_utc()
        self.assertEqual(
            dash_admin.sync_link_count, self.env[LINK].sudo().search_count([])
        )
        self.assertEqual(
            dash_admin.sync_exchange_today_count,
            self.env[EVENT].sudo().search_count([("date", ">=", today)]),
        )

    def test_exchange_today_action(self):
        self._trace_figures()
        self.env.invalidate_all()
        action = self.dash.with_user(self.user_a).action_open_sync_exchanges_today()
        self.assertEqual(action["res_model"], EVENT)
        self.assertEqual(
            self.env[EVENT].with_user(self.user_a).search_count(action["domain"]), 2
        )

    def test_exchanges_searchable_by_user(self):
        self._trace_figures()
        self.env.invalidate_all()
        Event = self.env[EVENT].with_user(self.user_a)
        self.assertFalse(Event.search([("user_id", "=", self.user_b.id)]))
        self.assertEqual(len(Event.search([("user_id", "=", self.user_a.id)])), 3)
        self.assertEqual(len(Event.search([("res_model", "=", "res.partner")])), 3)

    def test_search_views_offer_filters(self):
        for model, names in (
            (
                LINK,
                [
                    "mine",
                    "group_user",
                    "group_device",
                    "group_model",
                    "group_last_event",
                ],
            ),
            (EVENT, ["group_event", "group_device", "group_date"]),
        ):
            arch = etree.fromstring(
                self.env[model].get_view(view_type="search")["arch"]
            )
            for name in names:
                self.assertTrue(
                    arch.xpath(f"//filter[@name='{name}']"), f"{model}: {name}"
                )

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        Menu = self.env["ir.ui.menu"].with_context(lang="fr_CA")
        for xmlid, name in (
            ("menu_erplibre_mobile_sync", "Synchros"),
            ("menu_erplibre_mobile_sync_links", "Liens"),
            ("menu_erplibre_mobile_sync_exchanges", "Échanges"),
        ):
            self.assertEqual(Menu.browse(self.env.ref(PREFIX + xmlid).id).name, name)
        dash_fr = self.env["erplibre.mobile.dashboard"].with_context(lang="fr_CA")
        field = "sync_exchange_today_count"
        self.assertEqual(
            dash_fr.fields_get([field], ["string"])[field]["string"],
            "Échanges aujourd'hui",
        )

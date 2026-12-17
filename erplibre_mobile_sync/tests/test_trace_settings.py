# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.erplibre_mobile_pairing.tests.common import PairingCommon

DETAIL = "erplibre_mobile_sync.trace_detail"
PURGE = "erplibre_mobile_sync.trace_purge"
RETENTION = "erplibre_mobile_sync.trace_retention_days"


@tagged("post_install", "-at_install")
class TestTraceSettings(PairingCommon):
    """The detail setting, the exchange purge and its retention."""

    def setUp(self):
        super().setUp()
        self.partner = self.env["res.partner"].create({"name": "Example partner"})
        self.links = self.env["erplibre.mobile.sync.link"]
        self.icp = self.env["ir.config_parameter"].sudo()

    def test_detail_off_by_default(self):
        self.assertEqual(
            self.links.with_user(self.user_a).mobile_trace_settings(), {"detail": False}
        )
        settings = self.env["res.config.settings"].create({})
        self.assertFalse(settings.erplibre_mobile_sync_trace_detail)
        self.assertFalse(settings.erplibre_mobile_sync_trace_purge)
        self.assertFalse(self.links._trace_purge_enabled())
        self.assertEqual(settings.erplibre_mobile_sync_trace_retention_days, 90)

    def test_settings_roundtrip(self):
        self.env["res.config.settings"].create(
            {
                "erplibre_mobile_sync_trace_detail": True,
                "erplibre_mobile_sync_trace_purge": True,
                "erplibre_mobile_sync_trace_retention_days": 30,
            }
        ).execute()
        self.assertEqual(self.icp.get_param(DETAIL), "True")
        self.assertEqual(self.icp.get_param(PURGE), "True")
        self.assertTrue(self.links._trace_purge_enabled())
        self.assertEqual(self.icp.get_param(RETENTION), "30")
        self.assertEqual(
            self.links.with_user(self.user_a).mobile_trace_settings(), {"detail": True}
        )
        self.assertEqual(self.links._trace_retention_days(), 30)
        self.env["res.config.settings"].create(
            {"erplibre_mobile_sync_trace_purge": False}
        ).execute()
        self.assertFalse(self.icp.get_param(PURGE))
        self.assertFalse(self.links._trace_purge_enabled())

    def test_detail_never_on_for_portal(self):
        self.icp.set_param(DETAIL, "True")
        self.assertEqual(
            self.links.with_user(self.user_portal).mobile_trace_settings(),
            {"detail": False},
        )

    def test_retention_bounds(self):
        for days in (0, 3651):
            with self.subTest(days=days):
                settings = self.env["res.config.settings"].create(
                    {
                        "erplibre_mobile_sync_trace_purge": True,
                        "erplibre_mobile_sync_trace_retention_days": days,
                    }
                )
                with self.assertRaises(ValidationError):
                    settings.execute()
        for days in (1, 3650):
            with self.subTest(days=days):
                self.env["res.config.settings"].create(
                    {
                        "erplibre_mobile_sync_trace_purge": True,
                        "erplibre_mobile_sync_trace_retention_days": days,
                    }
                ).execute()
                self.assertEqual(self.links._trace_retention_days(), days)

    def test_hidden_retention_not_checked_while_purge_off(self):
        """A retention the view hides never blocks saving the other settings."""
        self.env["res.config.settings"].create(
            {
                "erplibre_mobile_sync_trace_detail": True,
                "erplibre_mobile_sync_trace_purge": False,
                "erplibre_mobile_sync_trace_retention_days": 0,
            }
        ).execute()
        self.assertEqual(self.icp.get_param(DETAIL), "True")
        self.assertEqual(self.links._trace_retention_days(), 90)

    def test_bad_stored_purge_is_off(self):
        for value in ("abc", "0", "False", "no"):
            with self.subTest(value=value):
                self.icp.set_param(PURGE, value)
                self.assertFalse(self.links._trace_purge_enabled())

    def test_bad_stored_retention_falls_back_to_default(self):
        for value in ("0", "-5", "abc", "3651"):
            with self.subTest(value=value):
                self.icp.set_param(RETENTION, value)
                self.assertEqual(self.links._trace_retention_days(), 90)

    def _trace_aged(self, ages):
        """Trace one exchange per age in days, return the event model."""
        now = fields.Datetime.now()
        entries = [
            {
                "model": "res.partner",
                "res_id": self.partner.id,
                "client_uuid": "example-0001",
                "event": "send",
                "at": (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            for days in ages
        ]
        self.assertEqual(
            self.links.with_user(self.user_a).mobile_trace(entries), len(ages)
        )
        return self.env["erplibre.mobile.sync.link.event"]

    def test_purge_off_by_default_keeps_every_exchange(self):
        events = self._trace_aged((4000, 100, 91, 1))
        self.assertFalse(self.icp.get_param(PURGE))
        self.assertEqual(events._cron_purge_exchanges(), 0)
        self.env.invalidate_all()
        link = self.links.sudo().search([])
        self.assertEqual(len(link.event_ids), 4)

    def test_purge_off_keeps_every_exchange_with_retention_set(self):
        self.icp.set_param(RETENTION, "1")
        self.icp.set_param(PURGE, "False")
        events = self._trace_aged((100, 2))
        self.assertEqual(events._cron_purge_exchanges(), 0)
        self.env.invalidate_all()
        self.assertEqual(len(self.links.sudo().search([]).event_ids), 2)

    def test_purge_drops_only_exchanges_past_retention(self):
        now = fields.Datetime.now()
        self.icp.set_param(PURGE, "True")
        events = self._trace_aged((100, 91, 89, 1))
        self.assertEqual(events._cron_purge_exchanges(), 2)
        self.env.invalidate_all()
        link = self.links.sudo().search([])
        self.assertEqual(len(link), 1)
        self.assertEqual(len(link.event_ids), 2)
        self.assertGreater(min(link.event_ids.mapped("date")), now - timedelta(days=90))
        self.assertEqual(link.first_sync.date(), (now - timedelta(days=100)).date())

    def test_purge_follows_the_days_kept(self):
        now = fields.Datetime.now()
        self.icp.set_param(PURGE, "True")
        self.icp.set_param(RETENTION, "10")
        events = self._trace_aged((30, 11, 9, 1))
        self.assertEqual(events._cron_purge_exchanges(), 2)
        self.env.invalidate_all()
        link = self.links.sudo().search([])
        self.assertEqual(len(link), 1)
        self.assertEqual(len(link.event_ids), 2)
        self.assertGreater(min(link.event_ids.mapped("date")), now - timedelta(days=10))

    def test_purge_with_bad_stored_days_keeps_90(self):
        self.icp.set_param(PURGE, "True")
        self.icp.set_param(RETENTION, "0")
        events = self._trace_aged((100, 89, 1))
        self.assertEqual(events._cron_purge_exchanges(), 1)
        self.env.invalidate_all()
        self.assertEqual(len(self.links.sudo().search([]).event_ids), 2)

    def test_purge_cron_declared(self):
        cron = self.env.ref(
            "erplibre_mobile_sync.ir_cron_erplibre_mobile_sync_purge_exchanges"
        )
        self.assertTrue(cron.active)
        self.assertEqual((cron.interval_number, cron.interval_type), (1, "days"))
        self.assertEqual(cron.code.strip(), "model._cron_purge_exchanges()")

    def test_settings_view_block(self):
        arch = etree.fromstring(
            self.env["res.config.settings"].get_view(view_type="form")["arch"]
        )
        block = arch.xpath(
            "//app[@name='erplibre_mobile_pairing']"
            "//block[@name='erplibre_mobile_sync_trace']"
        )
        self.assertEqual(len(block), 1)
        for name in (
            "erplibre_mobile_sync_trace_detail",
            "erplibre_mobile_sync_trace_purge",
            "erplibre_mobile_sync_trace_retention_days",
        ):
            self.assertTrue(block[0].xpath(f".//field[@name='{name}']"), name)
        setting = block[0].xpath(".//setting[@id='erplibre_mobile_sync_trace_purge']")
        self.assertEqual(len(setting), 1)
        self.assertIn("20 newest exchanges", setting[0].get("help"))
        days = setting[0].xpath(
            ".//field[@name='erplibre_mobile_sync_trace_retention_days']"
        )
        self.assertEqual(len(days), 1)
        hiders = [
            node.get("invisible")
            for node in days[0].iterancestors()
            if node.get("invisible")
        ]
        self.assertEqual(hiders, ["not erplibre_mobile_sync_trace_purge"])
        self.assertFalse(setting[0].get("invisible"))

    def test_fr_ca_translations(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        self.env["ir.module.module"]._load_module_terms(
            ["erplibre_mobile_sync"], ["fr_CA"]
        )
        strings = (
            self.env["res.config.settings"]
            .with_context(lang="fr_CA")
            .fields_get(
                [
                    "erplibre_mobile_sync_trace_detail",
                    "erplibre_mobile_sync_trace_purge",
                    "erplibre_mobile_sync_trace_retention_days",
                ],
                ["string"],
            )
        )
        self.assertEqual(
            strings["erplibre_mobile_sync_trace_detail"]["string"],
            "Traçabilité détaillée des synchros",
        )
        self.assertEqual(
            strings["erplibre_mobile_sync_trace_purge"]["string"],
            "Purger les anciens échanges de synchro",
        )
        self.assertEqual(
            strings["erplibre_mobile_sync_trace_retention_days"]["string"],
            "Conserver (jours)",
        )
        events = (
            self.env["erplibre.mobile.sync.link.event"]
            .with_context(lang="fr_CA")
            .fields_get(["changes_summary", "date"], ["string"])
        )
        self.assertEqual(events["changes_summary"]["string"], "Changements")
        self.assertEqual(events["date"]["string"], "Date")

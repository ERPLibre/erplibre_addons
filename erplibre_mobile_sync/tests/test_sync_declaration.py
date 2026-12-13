# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from odoo.tests import tagged

from ..sync_models import SYNC_MODELS
from .common import SyncCommon

_VALID = "_erplibre_mobile_sync_valid"


@tagged("post_install", "-at_install")
class TestSyncDeclaration(SyncCommon):
    def _check(self, declarations):
        return self.env["erplibre.mobile.sync.check"]._check_declarations(declarations)

    def test_shipped_declarations_valid(self):
        self.assertEqual(self._check(SYNC_MODELS), {})

    def test_absent_model_ignored(self):
        absent = {"x.absent.example": {"domain": [], "owners": []}}
        self.assertEqual(self._check(absent), {})
        with patch.dict(SYNC_MODELS, absent):
            self._note(self.user_a)
            self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_bad_entry_logged_and_skipped(self):
        cases = {
            "name": {"domain": [], "owners": ["name"]},
            "x_absent_example": {"domain": [], "owners": ["x_absent_example"]},
            "'field'": {"domain": [], "owners": ["user_ids"], "field": ["name"]},
            "domain": {"owners": ["user_ids"]},
            "x_absent_domain": {
                "domain": [("x_absent_domain", "=", 1)],
                "owners": ["user_ids"],
            },
            "x_absent_method": {
                "domain": [],
                "owners": [],
                "owners_method": "x_absent_method",
            },
        }
        for word, entry in cases.items():
            with self.subTest(word):
                problems = self._check({"project.task": entry})
                self.assertEqual(list(problems), ["project.task"])
                self.assertIn(word, " ".join(problems["project.task"]))

    def test_bad_entry_skipped_at_registry_load(self):
        registry = self.env.registry
        self.addCleanup(setattr, registry, _VALID, getattr(registry, _VALID, None))
        device_model = type(self.env["erplibre.mobile.device"])
        added = {
            "res.partner": {"domain": [], "owners": ["name"]},
            "res.partner.category": {"domain": [], "owners": []},
        }
        with patch.dict(SYNC_MODELS, added):
            with self.assertLogs("odoo.addons.erplibre_mobile_sync", "ERROR") as logs:
                self.env["erplibre.mobile.sync.check"]._register_hook()
            self.assertIn("res.partner", logs.output[0])
            self.assertEqual(
                getattr(registry, _VALID), {"project.task", "res.partner.category"}
            )
            with patch.object(device_model, "_ntfy_signal_users") as sig:
                self.env["res.partner"].create({"name": "Example partner"})
            sig.assert_not_called()
            self._note(self.user_a)
            self._commit()
        self.assertEqual(self._urls(), self._expected_a())

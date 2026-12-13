# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from odoo import Command
from odoo.tests import tagged

from .common import SyncCommon


@tagged("post_install", "-at_install")
class TestTaskSyncSignal(SyncCommon):
    def test_create_signals_owner_devices(self):
        self._note(self.user_a)
        self.env.flush_all()
        self.post.assert_not_called()
        self.env.cr.postcommit.run()
        self.assertEqual(self._urls(), self._expected_a())

    def test_write_signals(self):
        note = self._note(self.user_a)
        self._commit()
        self.post.reset_mock()
        note.with_user(self.user_a).write({"name": "Other example"})
        self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_unlink_signals(self):
        note = self._note(self.user_a)
        self._commit()
        self.post.reset_mock()
        note.with_user(self.user_a).unlink()
        self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_note_moved_into_project_signals(self):
        note = self._note(self.user_a)
        self._commit()
        self.post.reset_mock()
        project = self.env["project.project"].create({"name": "Example project"})
        note.with_user(self.user_a).write({"project_id": project.id})
        self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_project_task_signals_assignees(self):
        project = self.env["project.project"].create({"name": "Example project"})
        self._note(self.user_a, project_id=project.id)
        self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_creator_owns_unassigned_note(self):
        note = self._note(self.user_a, user_ids=[Command.clear()])
        # Odoo re-adds the creator on create; the write path does not, so
        # clearing afterwards leaves the creator as the only owner.
        note.sudo().write({"user_ids": [Command.clear()]})
        self.assertFalse(note.user_ids)
        self._commit()
        self.post.reset_mock()
        note.with_user(self.user_a).write({"name": "Renamed example"})
        self._commit()
        self.assertEqual(self._urls(), self._expected_a())

    def test_no_content_in_message(self):
        self._note(self.user_a, name="Private example text")
        self._commit()
        self.assertTrue(self.post.call_args_list)
        self.assertNotIn("Private example text", str(self.post.call_args_list))

    def test_batch_signals_each_owner_once(self):
        note = self._note(self.user_a)
        project = self.env["project.project"].create({"name": "Example project"})
        task = self.env["project.task"].create(
            {
                "name": "Example task",
                "project_id": project.id,
                "user_ids": [Command.set(self.user_b.ids)],
            }
        )
        self._commit()
        self.post.reset_mock()
        # user_a may write the project task of user_b but not read user_b's
        # devices: b1 is only reached if the signal reads devices in sudo.
        (note | task).with_user(self.user_a).write({"name": "Batch example"})
        self._commit()
        self.assertEqual(self._urls(), sorted(self._expected_a() + self._expected_b()))

    def test_batch_creator_fallback_per_record(self):
        assigned = self._note(self.user_b)
        unassigned = self._note(self.user_a, user_ids=[Command.clear()])
        unassigned.sudo().write({"user_ids": [Command.clear()]})
        self.assertFalse(unassigned.user_ids)
        self._commit()
        self.post.reset_mock()
        # The assigned record comes first: the owners it adds must not keep
        # the unassigned one from falling back to its creator. Neither user
        # may write the other's note, so the batch is written as superuser.
        (assigned | unassigned).with_env(self.env).write({"name": "Batch example"})
        self._commit()
        self.assertEqual(self._urls(), sorted(self._expected_a() + self._expected_b()))

    def test_no_creator_fallback_without_log_access(self):
        # bus.presence has a res.users field and no create_uid.
        presence = self.env["bus.presence"].new({})
        spec = {"domain": [], "owners": ["user_id"]}
        self.assertFalse(presence._erplibre_mobile_sync_owners(spec))

    def test_undeclared_model_untouched(self):
        device_model = type(self.env["erplibre.mobile.device"])
        partner_model = type(self.env["res.partner"])
        # autospec: a bare MagicMock answers every attribute, so unlink would
        # take it for an @api.ondelete method and memoize it on the class.
        with (
            patch.object(device_model, "_ntfy_signal_users") as sig,
            patch.object(
                partner_model, "_erplibre_mobile_sync_owners", autospec=True
            ) as owners,
        ):
            partner = self.env["res.partner"].create({"name": "Example partner"})
            partner.write({"name": "Other example partner"})
            partner.unlink()
        owners.assert_not_called()
        sig.assert_not_called()

    def test_no_ntfy_url_no_post(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("erplibre_mobile_pairing.ntfy_url", "")
        device_model = type(self.env["erplibre.mobile.device"])
        with patch.object(
            device_model,
            "_ntfy_signal_users",
            autospec=True,
            side_effect=device_model._ntfy_signal_users,
        ) as sig:
            self._note(self.user_a)
        self._commit()
        sig.assert_called()
        self.post.assert_not_called()

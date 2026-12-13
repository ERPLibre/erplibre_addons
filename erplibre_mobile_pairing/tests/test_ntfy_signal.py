# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta
from unittest.mock import patch

import requests

from odoo import fields

from ..const import (
    NTFY_MAX_DEVICES_PER_USER,
    NTFY_POSTCOMMIT_KEY,
    NTFY_TIMEOUT_SECONDS,
)
from .common import NtfySetupMixin, PairingCommon

ICP = "erplibre_mobile_pairing."


class TestNtfySignal(NtfySetupMixin, PairingCommon):
    def _signal(self, users):
        self.env["erplibre.mobile.device"]._ntfy_signal_users(users)

    def _urls(self):
        return sorted(c.args[0] for c in self.post.call_args_list)

    def test_signal_each_active_device_after_commit(self):
        self._signal(self.user_a)
        self.post.assert_not_called()  # nothing leaves before the commit
        self.env.cr.postcommit.run()
        self.assertEqual(
            self._urls(),
            [
                "https://ntfy.example.org/erplibre-example-a1",
                "https://ntfy.example.org/erplibre-example-a2",
            ],
        )
        for call in self.post.call_args_list:
            self.assertEqual(call.kwargs["data"], b"changed")
            self.assertEqual(
                call.kwargs["headers"], {"Authorization": "Bearer tk_example"}
            )
            self.assertEqual(call.kwargs["timeout"], NTFY_TIMEOUT_SECONDS)

    def test_rollback_publishes_nothing(self):
        self._signal(self.user_a)
        self.env.cr.postcommit.clear()  # what Cursor.rollback does
        self.env.cr.postcommit.run()
        self.post.assert_not_called()

    def test_one_publish_per_device_per_transaction(self):
        self._signal(self.user_a)
        self._signal(self.user_a)
        self._signal(self.user_a | self.user_b)
        self._commit()
        self.assertEqual(len(self.post.call_args_list), 3)
        self.assertIn("https://ntfy.example.org/erplibre-example-b1", self._urls())

    def test_no_ntfy_url_skips(self):
        self.env["ir.config_parameter"].sudo().set_param(ICP + "ntfy_url", "")
        self._signal(self.user_a)
        self.assertNotIn(NTFY_POSTCOMMIT_KEY, self.env.cr.postcommit.data)
        self._commit()
        self.post.assert_not_called()

    def test_publish_uses_publish_token(self):
        # The phones hold the read-only token; the server posts with its own.
        self._signal(self.user_a)
        self._commit()
        self.assertTrue(self.post.call_args_list)
        self.assertNotIn("tk_read_example", str(self.post.call_args_list))

    def test_publish_reuses_one_session(self):
        self._signal(self.user_a | self.user_b)
        self._commit()
        self.assertEqual(self.post.call_count, 3)
        self.session.assert_called_once()
        self.session.return_value.close.assert_called_once()

    def test_publish_stops_at_deadline(self):
        # The clock reads 0 at the start, then 1 before the first post and
        # 11 before the second: past the deadline, the rest is skipped.
        self._signal(self.user_a)
        clock = "odoo.addons.erplibre_mobile_pairing.models.erplibre_mobile_device"
        with (
            patch(f"{clock}.monotonic", side_effect=[0, 1, 11]),
            self.assertLogs(level="WARNING") as logs,
        ):
            self._commit()
        self.assertEqual(self.post.call_count, 1)
        self.assertEqual(self.post.call_args.kwargs["timeout"], NTFY_TIMEOUT_SECONDS)
        self.assertIn("1 topic", "\n".join(logs.output))

    def test_signal_caps_devices_per_user(self):
        now = fields.Datetime.now()
        topics = []
        for index in range(NTFY_MAX_DEVICES_PER_USER + 2):
            topic = f"erplibre-example-c{index:02d}"
            topics.append(topic)
            self._device(
                self.user_b,
                ntfy_topic=topic,
                last_activity=now - timedelta(minutes=index),
            )
        self._signal(self.user_b)
        self._commit()
        posted = {url.rsplit("/", 1)[1] for url in self._urls()}
        # The most recently active devices of the user.
        self.assertEqual(posted, set(topics[:NTFY_MAX_DEVICES_PER_USER]))

    def test_no_token_no_header(self):
        self.env["ir.config_parameter"].sudo().set_param(ICP + "ntfy_publish_token", "")
        self._signal(self.user_a)
        self._commit()
        self.assertTrue(self.post.call_args_list)
        for call in self.post.call_args_list:
            self.assertEqual(call.kwargs["headers"], {})

    def test_publish_failure_never_raises(self):
        self.post.side_effect = requests.ConnectionError("example")
        self._signal(self.user_a)
        with self.assertLogs(level="WARNING") as logs:
            self._commit()
        self.assertEqual(self.post.call_count, 2)
        output = "\n".join(logs.output)
        for secret in ("erplibre-example-a", "tk_example", "ntfy.example.org"):
            self.assertNotIn(secret, output)

    def test_refused_publish_logged_with_status(self):
        # A server that refuses the token answers 403: the post fails and
        # its status is logged, still without a secret.
        refused = requests.Response()
        refused.status_code = 403
        refused.url = "https://ntfy.example.org/erplibre-example-a1"
        self.post.return_value = refused
        self._signal(self.user_a)
        with self.assertLogs(level="WARNING") as logs:
            self._commit()
        output = "\n".join(logs.output)
        self.assertIn("HTTPError 403", output)
        for secret in ("erplibre-example-a", "tk_example", "ntfy.example.org"):
            self.assertNotIn(secret, output)

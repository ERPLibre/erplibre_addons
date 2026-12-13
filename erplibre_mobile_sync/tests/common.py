# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from unittest import SkipTest

from odoo import Command

from odoo.addons.erplibre_mobile_pairing.tests.common import (
    NtfySetupMixin,
    PairingCommon,
)


class SyncCommon(NtfySetupMixin, PairingCommon):
    """Notes of the pairing users, and the ntfy URLs their devices receive.

    The module does not depend on project: a test class built on this one is
    tagged ``post_install`` and skips where project is not installed.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "project.task" not in cls.env:
            raise SkipTest("project is not installed")
        group = cls.env.ref("project.group_project_user")
        (cls.user_a | cls.user_b).write({"groups_id": [Command.link(group.id)]})

    def _note(self, user, **vals):
        """Create, as ``user``, a task without project assigned to ``user``."""
        values = {"name": "Example note", "project_id": False}
        if "user_ids" not in vals:
            values["user_ids"] = [Command.set(user.ids)]
        values.update(vals)
        return self.env["project.task"].with_user(user).create(values)

    def _urls(self):
        return sorted(c.args[0] for c in self.post.call_args_list)

    def _expected_a(self):
        return [
            "https://ntfy.example.org/erplibre-example-a1",
            "https://ntfy.example.org/erplibre-example-a2",
        ]

    def _expected_b(self):
        return ["https://ntfy.example.org/erplibre-example-b1"]

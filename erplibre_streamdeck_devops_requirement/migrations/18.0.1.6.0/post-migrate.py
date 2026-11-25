# Copyright 2026 TechnoLibre inc. - Mathieu Benoit
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Bring a base at 18.0.1.5.0 to the data files, by the migration of
18.0.1.5.0 run again.

Odoo runs the migration of a version only for a base installed below it.
A base can hold 18.0.1.5.0 with the records of an earlier state of the
data files, the version number unchanged while its migration grew: an
upgrade to a later 18.0.1.5.0 then leaves its rewritten records, its
removed proofs and its stale citations as they are. This script runs
the migration of 18.0.1.5.0 from its own file, with its REWRITTEN,
MOVED, DELETED and citation rules; that migration is idempotent, so a
base from an older version, which runs it just before this script, ends
the same. A hand edit of a record it does not name stays.

The manual check of SD-GREPO-R90, rewritten in this version, is among
the records that migration loads again from its file.
"""

import importlib.util

from odoo.tools.misc import file_path

MODULE = "erplibre_streamdeck_devops_requirement"
PREVIOUS = "%s/migrations/18.0.1.5.0/post-migrate.py" % MODULE


def migrate(cr, version):
    if not version:
        return
    _previous().migrate(cr, version)


def _previous():
    """The migration script of 18.0.1.5.0, loaded from its file: its
    directory name is no Python package."""
    spec = importlib.util.spec_from_file_location(
        "%s_post_migrate_18_0_1_5_0" % MODULE, file_path(PREVIOUS)
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script

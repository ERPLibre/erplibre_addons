# Copyright 2026 TechnoLibre inc. - Mathieu Benoit
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Bring a base at 18.0.1.5.0 to the data files, by the migration of
18.0.1.5.0 run again with the records of this version added.

Odoo runs the migration of a version only for a base installed below it.
A base can hold 18.0.1.5.0 with the records of an earlier state of the
data files, the version number unchanged while its migration grew: an
upgrade to a later 18.0.1.5.0 then leaves its rewritten records, its
removed proofs and its stale citations as they are. This script runs
the migration of 18.0.1.5.0 from its own file, with its REWRITTEN,
MOVED, DELETED and citation rules, REWRITTEN merged with the one of this
version; that migration is idempotent, so a base from an older version,
which runs it just before this script, ends the same. A hand edit of a
record neither list names stays.

The manual check of SD-GREPO-R90, rewritten in 18.0.1.5.0, is among the
records that migration loads again from its file.

The requirements of MOBILE are rewritten too, with every proof that cites
one of them in the proof file: none of these proofs exists below this
version, so the file names them all.

The proofs of DELETED, whose requirement this version puts out of scope,
are removed after the records are loaded, with those of 18.0.1.5.0.
"""

import importlib.util

from lxml import etree

from odoo.tools.misc import file_path

MODULE = "erplibre_streamdeck_devops_requirement"
PREVIOUS = "%s/migrations/18.0.1.5.0/post-migrate.py" % MODULE
REQUIREMENTS = "data/devops_requirement.xml"
PROOFS = "data/devops_requirement_test.xml"

# Data file -> XML ids of its records rewritten in this version: the
# requirements that the tests of ERPLibre, of the extension, of the deck
# program and of the games close or narrow, their proofs, new in this
# version, and the manual steps of the checks a real deck needs.
REWRITTEN = {
    "data/devops_requirement_test.xml": (
        # The tests of the extension that close or narrow its SD-EXT rows,
        # and the identity rows SD-RENAME-R44, R66 and R68.
        "test_sd_ext_r09_1",
        "test_sd_ext_r24_1",
        "test_sd_ext_r24_2",
        "test_sd_ext_r28_3",
        "test_sd_ext_r32_1",
        "test_sd_ext_r33_1",
        "test_sd_ext_r34_1",
        "test_sd_ext_r35_1",
        "test_sd_ext_r36_1",
        "test_sd_ext_r37_1",
        "test_sd_ext_r37_2",
        "test_sd_ext_r38b_1",
        "test_sd_ext_r40_1",
        "test_sd_ext_r40_2",
        "test_sd_ext_r40_3",
        "test_sd_ext_r44_1",
        "test_sd_ext_r44_2",
        "test_sd_ext_r46b_1",
        "test_sd_ext_r50b_1",
        "test_sd_ext_r52_1",
        "test_sd_ext_r52_2",
        "test_sd_ext_r56_1",
        "test_sd_ext_r57_1",
        "test_sd_ext_r57_2",
        "test_sd_ext_r58_1",
        "test_sd_ext_r62_1",
        "test_sd_ext_r62_2",
        "test_sd_ext_r63_1",
        "test_sd_ext_r63_2",
        "test_sd_ext_r64b_1",
        "test_sd_ext_r65_2",
        "test_sd_ext_r67_1",
        "test_sd_ext_r68_1",
        "test_sd_ext_r69_1",
        "test_sd_ext_r72_1",
        "test_sd_ext_r73_1",
        "test_sd_ext_r73_2",
        "test_sd_ext_r73_3",
        "test_sd_ext_r73_4",
        "test_sd_ext_r73_5",
        "test_sd_ext_r73_6",
        "test_sd_ext_r73_7",
        "test_sd_ext_r73_8",
        "test_sd_ext_r74_1",
        "test_sd_ext_r74_2",
        "test_sd_ext_r75_1",
        "test_sd_ext_r76_1",
        "test_sd_ext_r76_2",
        "test_sd_ext_r77_1",
        "test_sd_ext_r78_1",
        "test_sd_ext_r78_2",
        "test_sd_ext_r79_1",
        "test_sd_ext_r79_2",
        "test_sd_ext_r81_1",
        "test_sd_ext_r82_1",
        "test_sd_ext_r84b_1",
        "test_sd_ext_r86_1",
        "test_sd_ext_r86_2",
        "test_sd_ext_r87_1",
        "test_sd_ext_r88_1",
        "test_sd_ext_r88_2",
        "test_sd_ext_r89_1",
        "test_sd_ext_r89_2",
        "test_sd_ext_r90_1",
        "test_sd_ext_r91_1",
        "test_sd_ext_r91_2",
        "test_sd_ext_r91_3",
        "test_sd_ext_r91_4",
        "test_sd_ext_r91_5",
        "test_sd_ext_r93_1",
        "test_sd_ext_r94_1",
        "test_sd_ext_r94_2",
        "test_sd_ext_r94_3",
        "test_sd_ext_r94_4",
        "test_sd_ext_r95_1",
        "test_sd_ext_r96_1",
        "test_sd_ext_r98_1",
        "test_sd_ext_r98_2",
        "test_sd_ext_r103_1",
        "test_sd_ext_r108_1",
        "test_sd_ext_r110_1",
        "test_sd_ext_r111_1",
        "test_sd_ext_r111_2",
        "test_sd_ext_r116_1",
        "test_sd_ext_r116_2",
        "test_sd_ext_r122_4",
        "test_sd_ext_r124_1",
        "test_sd_ext_r126_1",
        "test_sd_ext_r127_1",
        "test_sd_ext_r129_1",
        "test_sd_ext_r129_2",
        "test_sd_ext_r130_1",
        "test_sd_ext_r130_2",
        "test_sd_ext_r131_1",
        "test_sd_ext_r131_2",
        "test_sd_ext_r131_3",
        "test_sd_rename_r66_1",
        # The tests and documents of ERPLibre: the installer, the manifest
        # guard, the TODO menu, Status and Diagnosis, the hand-over and the
        # long test.
        "test_sd_ext_r102_2",
        "test_sd_deploy_r04_1",
        "test_sd_deploy_r04_2",
        "test_sd_grepo_r86_1",
        "test_sd_grepo_r86_2",
        "test_sd_grepo_r86_3",
        "test_sd_plugin_r81b_1",
        "test_sd_plugin_r81b_2",
        "test_sd_plugin_r118_1",
        "test_sd_plugin_r118_2",
        "test_sd_plugin_r118_3",
        "test_sd_service_r80_1",
        "test_sd_service_r80_2",
        "test_sd_service_r80_3",
        "test_sd_service_r83_1",
        "test_sd_service_r83_2",
        "test_sd_service_r83_3",
        "test_sd_service_r88_1",
        "test_sd_service_r88_2",
        "test_sd_service_r88_3",
        # The tests and the README of the deck program.
        "test_sd_plugin_r94_1",
        "test_sd_plugin_r94_2",
        "test_sd_rename_r11_4",
        "test_sd_rename_r11_5",
        # The tests of the games, and the rows they or the manual checklist
        # of the extension hold.
        "test_sd_gsplit_r12_3",
        "test_sd_grepo_r90_1",
        "test_sd_gsplit_r59_4",
    ),
    "data/devops_requirement.xml": (
        # The tests of the extension that close or narrow its SD-EXT rows,
        # and the identity rows SD-RENAME-R44, R66 and R68.
        "req_sd_ext_r09",
        "req_sd_ext_r13",
        "req_sd_ext_r24",
        "req_sd_ext_r28",
        "req_sd_ext_r32",
        "req_sd_ext_r33",
        "req_sd_ext_r34",
        "req_sd_ext_r35",
        "req_sd_ext_r36",
        "req_sd_ext_r37",
        "req_sd_ext_r38b",
        "req_sd_ext_r40",
        "req_sd_ext_r44",
        "req_sd_ext_r46b",
        "req_sd_ext_r50b",
        "req_sd_ext_r52",
        "req_sd_ext_r56",
        "req_sd_ext_r57",
        "req_sd_ext_r58",
        "req_sd_ext_r62",
        "req_sd_ext_r63",
        "req_sd_ext_r64b",
        "req_sd_ext_r65",
        "req_sd_ext_r67",
        "req_sd_ext_r68",
        "req_sd_ext_r69",
        "req_sd_ext_r72",
        "req_sd_ext_r73",
        "req_sd_ext_r74",
        "req_sd_ext_r75",
        "req_sd_ext_r76",
        "req_sd_ext_r77",
        "req_sd_ext_r78",
        "req_sd_ext_r79",
        "req_sd_ext_r81",
        "req_sd_ext_r82",
        "req_sd_ext_r84b",
        "req_sd_ext_r86",
        "req_sd_ext_r87",
        "req_sd_ext_r88",
        "req_sd_ext_r89",
        "req_sd_ext_r90",
        "req_sd_ext_r91",
        "req_sd_ext_r92",
        "req_sd_ext_r93",
        "req_sd_ext_r94",
        "req_sd_ext_r95",
        "req_sd_ext_r96",
        "req_sd_ext_r98",
        "req_sd_ext_r103",
        "req_sd_ext_r108",
        "req_sd_ext_r110",
        "req_sd_ext_r111",
        "req_sd_ext_r115",
        "req_sd_ext_r116",
        "req_sd_ext_r118",
        "req_sd_ext_r122",
        "req_sd_ext_r124",
        "req_sd_ext_r126",
        "req_sd_ext_r127",
        "req_sd_ext_r129",
        "req_sd_ext_r130",
        "req_sd_ext_r131",
        "req_sd_rename_r44",
        "req_sd_rename_r66",
        "req_sd_rename_r68",
        # The tests and documents of ERPLibre: the installer, the manifest
        # guard, the TODO menu, Status and Diagnosis, the hand-over and the
        # long test.
        "req_sd_ext_r102",
        "req_sd_deploy_r04",
        "req_sd_deploy_r126",
        "req_sd_grepo_r86",
        "req_sd_plugin_r81b",
        "req_sd_plugin_r118",
        "req_sd_service_r80",
        "req_sd_service_r81",
        "req_sd_service_r83",
        "req_sd_service_r88",
        # The tests and the README of the deck program.
        "req_sd_defects_r86",
        "req_sd_defects_r93",
        "req_sd_plugin_r94",
        "req_sd_rename_r11",
        # The tests of the games, and the rows they or the manual checklist
        # of the extension hold.
        "req_sd_gsplit_r12",
        "req_sd_grepo_r90",
        "req_sd_gsplit_r59",
        "req_sd_gsplit_r17",
        # The checks a real deck needs, their manual steps named.
        "req_sd_grepo_r87",
        "req_sd_plugin_r112",
        "req_sd_service_r69",
    ),
    # The inventory page of the preferences follows the network page, the
    # Device page gone.
    "data/requirement_inventory.xml": ("test_sd_inv_r12_2",),
    "data/requirement_control.xml": (
        # The sweep of the comments of the control, which proves part of
        # SD-CTL-R49.
        "req_sd_ctl_r49",
        "test_sd_ctl_r49_1",
        "test_sd_ctl_r49_2",
        "test_sd_ctl_r49_3",
        "test_sd_ctl_r49_4",
    ),
}


# XML ids of the proofs removed from the data files in this version: the
# Device page of the preferences is out of scope (SD-EXT-R92), and a
# non-goal carries no proof.
DELETED = ("test_sd_ext_r92_1",)

# The requirements of the mobile application that its JVM and vitest tests
# close or narrow, and those whose check on a phone names its steps.
MOBILE = (
    # The bundle build, extraction and edit mode.
    "req_sd_bundle_r01",
    "req_sd_bundle_r02",
    "req_sd_bundle_r03",
    "req_sd_bundle_r04",
    "req_sd_bundle_r06",
    "req_sd_bundle_r07",
    "req_sd_bundle_r08",
    "req_sd_bundle_r09",
    "req_sd_bundle_r10",
    "req_sd_bundle_r11",
    "req_sd_bundle_r12",
    "req_sd_bundle_r13",
    "req_sd_bundle_r14",
    "req_sd_bundle_r15",
    "req_sd_bundle_r16",
    "req_sd_bundle_r17",
    "req_sd_bundle_r18",
    "req_sd_bundle_r19",
    "req_sd_bundle_r20",
    "req_sd_bundle_r21",
    "req_sd_bundle_r22",
    "req_sd_bundle_r23",
    "req_sd_bundle_r24",
    "req_sd_bundle_r25",
    "req_sd_bundle_r26",
    "req_sd_bundle_r27",
    "req_sd_bundle_r28",
    "req_sd_bundle_r29",
    "req_sd_bundle_r30",
    "req_sd_bundle_r31",
    "req_sd_bundle_r32",
    "req_sd_bundle_r33",
    "req_sd_bundle_r34",
    "req_sd_bundle_r35",
    "req_sd_bundle_r36",
    "req_sd_bundle_r37",
    "req_sd_bundle_r38",
    "req_sd_bundle_r39",
    "req_sd_bundle_r40",
    "req_sd_bundle_r41",
    "req_sd_bundle_r42",
    "req_sd_bundle_r43",
    "req_sd_bundle_r44",
    "req_sd_bundle_r45",
    "req_sd_bundle_r47",
    "req_sd_bundle_r48",
    "req_sd_bundle_r49",
    "req_sd_bundle_r51",
    "req_sd_bundle_r52",
    "req_sd_bundle_r53",
    "req_sd_bundle_r57",
    "req_sd_bundle_r59",
    "req_sd_bundle_r60",
    "req_sd_bundle_r61",
    "req_sd_bundle_r63",
    "req_sd_bundle_r64",
    "req_sd_bundle_r66",
    # The native Stream Deck plugin.
    "req_sd_mobplug_r01",
    "req_sd_mobplug_r02",
    "req_sd_mobplug_r03",
    "req_sd_mobplug_r04",
    "req_sd_mobplug_r05",
    "req_sd_mobplug_r06",
    "req_sd_mobplug_r07",
    "req_sd_mobplug_r08",
    "req_sd_mobplug_r09",
    "req_sd_mobplug_r10",
    "req_sd_mobplug_r11",
    "req_sd_mobplug_r12",
    "req_sd_mobplug_r13",
    "req_sd_mobplug_r14",
    "req_sd_mobplug_r15",
    "req_sd_mobplug_r16",
    "req_sd_mobplug_r17",
    "req_sd_mobplug_r18",
    "req_sd_mobplug_r19",
    "req_sd_mobplug_r20",
    "req_sd_mobplug_r21",
    "req_sd_mobplug_r22",
    "req_sd_mobplug_r23",
    "req_sd_mobplug_r24",
    "req_sd_mobplug_r25",
    "req_sd_mobplug_r26",
    "req_sd_mobplug_r27",
    "req_sd_mobplug_r28",
    "req_sd_mobplug_r29",
    "req_sd_mobplug_r30",
    "req_sd_mobplug_r31",
    "req_sd_mobplug_r33",
    "req_sd_mobplug_r34",
    "req_sd_mobplug_r35",
    "req_sd_mobplug_r36",
    "req_sd_mobplug_r37",
    "req_sd_mobplug_r38",
    "req_sd_mobplug_r39",
    "req_sd_mobplug_r41",
    "req_sd_mobplug_r42",
    "req_sd_mobplug_r43",
    "req_sd_mobplug_r45",
    "req_sd_mobplug_r46",
    "req_sd_mobplug_r47",
    "req_sd_mobplug_r48",
    "req_sd_mobplug_r50",
    "req_sd_mobplug_r51",
    "req_sd_mobplug_r52",
    "req_sd_mobplug_r54",
    "req_sd_mobplug_r55",
    "req_sd_mobplug_r56",
    "req_sd_mobplug_r57",
    "req_sd_mobplug_r58",
    "req_sd_mobplug_r59",
    "req_sd_mobplug_r60",
    "req_sd_mobplug_r61",
    "req_sd_mobplug_r62",
    "req_sd_mobplug_r63",
    "req_sd_mobplug_r64",
    "req_sd_mobplug_r65",
    "req_sd_mobplug_r66",
    "req_sd_mobplug_r67",
    "req_sd_mobplug_r68",
    "req_sd_mobplug_r80",
    "req_sd_mobplug_r81",
    "req_sd_mobplug_r82",
    "req_sd_mobplug_r83",
    "req_sd_mobplug_r85",
    "req_sd_mobplug_r87",
    "req_sd_mobplug_r88",
    "req_sd_mobplug_r89",
)


def migrate(cr, version):
    if not version:
        return
    previous = _previous()
    rewritten = _merged(
        REWRITTEN,
        {REQUIREMENTS: MOBILE, PROOFS: _proofs_of(MOBILE)},
    )
    previous.REWRITTEN = _merged(previous.REWRITTEN, rewritten)
    previous.DELETED = previous.DELETED + tuple(
        x for x in DELETED if x not in previous.DELETED
    )
    previous.migrate(cr, version)


def _proofs_of(requirements):
    """The XML ids of the records of PROOFS whose requirement is one of
    `requirements`, in the order of the file."""
    root = etree.parse(file_path("%s/%s" % (MODULE, PROOFS))).getroot()
    return tuple(
        record.get("id")
        for record in root.iter("record")
        if record.xpath("string(field[@name='requirement_id']/@ref)")
        in requirements
    )


def _merged(first, second):
    """Data file -> the XML ids of `first` then those of `second` that
    `first` does not name."""
    merged = {name: tuple(xmlids) for name, xmlids in first.items()}
    for name, xmlids in second.items():
        known = merged.get(name, ())
        merged[name] = known + tuple(x for x in xmlids if x not in known)
    return merged


def _previous():
    """The migration script of 18.0.1.5.0, loaded from its file: its
    directory name is no Python package."""
    spec = importlib.util.spec_from_file_location(
        "%s_post_migrate_18_0_1_5_0" % MODULE, file_path(PREVIOUS)
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script

# Copyright 2026 TechnoLibre inc. - Mathieu Benoit
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import ast
import importlib.util

import polib
from lxml import etree

from odoo.tests.common import TransactionCase, tagged
from odoo.tools.misc import file_path

MODULE = "erplibre_streamdeck_devops_requirement"
MIGRATION = "%s/migrations/18.0.1.2.0/post-migrate.py" % MODULE
MIGRATION_1_3 = "%s/migrations/18.0.1.3.0/post-migrate.py" % MODULE
MIGRATION_1_4 = "%s/migrations/18.0.1.4.0/post-migrate.py" % MODULE
MIGRATION_1_5 = "%s/migrations/18.0.1.5.0/post-migrate.py" % MODULE
MIGRATION_1_6 = "%s/migrations/18.0.1.6.0/post-migrate.py" % MODULE
INVENTORY = "%s/data/requirement_inventory.xml" % MODULE
CONTROL = "%s/data/requirement_control.xml" % MODULE
MONITORING = "%s/data/requirement_monitoring.xml" % MODULE
AUDIT_PROOFS = "%s/data/devops_requirement_test.xml" % MODULE
REQUIREMENTS = "%s/data/devops_requirement.xml" % MODULE
# Une référence de preuve à un test qui n'existe pas, comme celle qu'une
# base du lot 1 garde d'un test renommé depuis.
GONE = (
    "odoo.addons.erplibre_streamdeck.tests.test_streamdeck_access."
    "TestStreamdeckAccess.test_a_test_renamed_since"
)
# Le nom qu'un test de contrat de l'extension portait jusqu'à son
# contrat 1.3, et qu'une base de la version 18.0.1.2.0 cite encore.
CONTRACT_1_2 = (
    "erplibre-home-gnome-extension:test/unit/contract.test.js::"
    "the contract is at 1.2 since the extension reports to Odoo"
)
# Le nom qu'il portait jusqu'au contrat 1.4, qu'une base de la version
# 18.0.1.3.0 cite encore.
CONTRACT_1_3 = (
    "erplibre-home-gnome-extension:test/unit/contract.test.js::"
    "the contract is at 1.3 since Odoo pilots the deck settings"
)
# Le nom qu'il portait jusqu'au contrat 1.5, qu'une base de la version
# 18.0.1.4.0 cite encore.
CONTRACT_1_4 = (
    "erplibre-home-gnome-extension:test/unit/contract.test.js::"
    "the contract is at 1.4 since Odoo lays out the home keys"
)
# Des requis que les tests d'ERPLibre, de l'extension, du deck, des jeux et
# de l'application mobile ferment ou précisent depuis le premier
# 18.0.1.5.0 poussé, un par sorte d'écriture : violé puis fait, fait en
# partie, fait par un test long, fait par un document, preuve ajoutée à
# d'autres, vérification à la main, un requis du pilotage, dans son propre
# fichier, et, pour l'application mobile, un test JUnit, un test vitest et
# une vérification sur téléphone.
CHANGED_SINCE_1_5 = {
    "req_sd_ext_r24": REQUIREMENTS,
    "req_sd_ext_r69": REQUIREMENTS,
    "req_sd_plugin_r118": REQUIREMENTS,
    "req_sd_service_r81": REQUIREMENTS,
    "req_sd_gsplit_r59": REQUIREMENTS,
    "req_sd_grepo_r87": REQUIREMENTS,
    "req_sd_ctl_r49": CONTROL,
    "req_sd_mobplug_r52": REQUIREMENTS,
    "req_sd_bundle_r40": REQUIREMENTS,
    "req_sd_mobplug_r57": REQUIREMENTS,
}
# Les preuves de ces requis qu'une base du premier 18.0.1.5.0 poussé n'a
# pas.
PROVED_SINCE_1_5 = (
    "test_sd_ext_r24_1",
    "test_sd_plugin_r118_1",
    "test_sd_gsplit_r59_4",
    "test_sd_ctl_r49_1",
    "test_sd_mobplug_r52_1",
    "test_sd_bundle_r40_1",
)
# Les champs d'un requis que la migration recharge de son fichier.
LOADED_FIELDS = ("done", "devsecops_stage", "achievement", "missing", "notes")


@tagged("post_install", "-at_install")
class TestRequirementUpgrade(TransactionCase):
    """Une base dont les requis viennent d'une version antérieure du
    module, mise à niveau.

    Les fichiers de données sont noupdate : une mise à niveau ne récrit
    aucun requis, et la migration récrit ceux dont le texte a changé
    depuis. Le test met la base dans l'état d'avant, lance le script de
    migration comme Odoo le lance, puis charge les traductions sans
    écraser, comme la mise à niveau qui le suit.
    """

    def _migrate(self, version, migration=MIGRATION):
        spec = importlib.util.spec_from_file_location(
            "streamdeck_requirement_post_migrate", file_path(migration)
        )
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        script.migrate(self.env.cr, version)

    @staticmethod
    def _in_file(xmlid, field, data=INVENTORY):
        [node] = etree.parse(file_path(data)).xpath(
            "//record[@id=$xmlid]/field[@name=$field]",
            xmlid=xmlid,
            field=field,
        )
        return node.text

    def test_an_upgrade_rewrites_the_requirements_rewritten_since(self):
        self.env["res.lang"]._activate_lang("fr_CA")
        requirement = self.env.ref("%s.req_sd_inv_r09" % MODULE)
        proof = self.env.ref("%s.test_sd_inv_r09_2" % MODULE)
        edited = self.env.ref("%s.req_sd_inv_r10" % MODULE)
        requirement.with_context(lang="en_US").write(
            {"name": "An outdated name", "achievement": "An outdated way"}
        )
        requirement.with_context(lang="fr_CA").write(
            {"name": "Un nom dépassé"}
        )
        proof.write({"reference": GONE})
        edited.with_context(lang="en_US").write({"name": "Edited by hand"})
        self._migrate("18.0.1.1.0")
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        name = self._in_file("req_sd_inv_r09", "name")
        self.assertEqual(requirement.with_context(lang="en_US").name, name)
        self.assertEqual(
            requirement.achievement,
            self._in_file("req_sd_inv_r09", "achievement"),
        )
        self.assertEqual(
            proof.reference, self._in_file("test_sd_inv_r09_2", "reference")
        )
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        self.assertEqual(
            requirement.with_context(lang="fr_CA").name, french[name]
        )
        # Un requis que la migration ne nomme pas garde sa retouche, et
        # ceux qu'elle récrit restent noupdate.
        self.assertEqual(
            edited.with_context(lang="en_US").name, "Edited by hand"
        )
        data = self.env["ir.model.data"].search(
            [
                ("module", "=", MODULE),
                ("name", "in", ["req_sd_inv_r09", "test_sd_inv_r09_2"]),
            ]
        )
        self.assertEqual(len(data), 2)
        self.assertTrue(all(data.mapped("noupdate")))

    def test_an_install_runs_no_rewrite(self):
        # Sans version installée, rien n'est récrit : l'installation vient
        # de charger les fichiers.
        proof = self.env.ref("%s.test_sd_inv_r09_2" % MODULE)
        proof.write({"reference": GONE})
        self._migrate(None)
        self.assertEqual(proof.reference, GONE)
        self._migrate(None, MIGRATION_1_6)
        self.assertEqual(proof.reference, GONE)

    def test_an_upgrade_to_1_3_follows_the_renamed_contract_test(self):
        requirement = self.env.ref("%s.req_sd_inv_r24" % MODULE)
        proof = self.env.ref("%s.test_sd_inv_r24_1" % MODULE)
        requirement.write({"achievement": "An outdated way"})
        proof.write({"reference": CONTRACT_1_2})
        self._migrate("18.0.1.2.0", MIGRATION_1_3)
        self.env.invalidate_all()
        reference = self._in_file("test_sd_inv_r24_1", "reference")
        self.assertNotEqual(reference, CONTRACT_1_2)
        self.assertEqual(proof.reference, reference)
        self.assertEqual(
            requirement.achievement,
            self._in_file("req_sd_inv_r24", "achievement"),
        )

    def test_an_upgrade_to_1_4_follows_the_renamed_contract_test(self):
        # Le contrat 1.4 renomme le test qui prouve SD-INV-R24 et
        # SD-CTL-R27 ; la disposition des touches fait mentir ce que
        # SD-CTL-R27 et SD-CTL-R43 disent de la version et des fichiers, et
        # SD-CTL-R47 gagne la règle des actions plugin du catalogue.
        proofs = {
            "test_sd_inv_r24_1": (INVENTORY, CONTRACT_1_3),
            "test_sd_ctl_r27_1": (CONTROL, CONTRACT_1_3),
        }
        for xmlid, (_data, former) in proofs.items():
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {"reference": former}
            )
        requirements = ("req_sd_ctl_r27", "req_sd_ctl_r43", "req_sd_ctl_r47")
        for xmlid in requirements:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {"achievement": "An outdated way"}
            )
        renamed = self.env.ref("%s.req_sd_ctl_r27" % MODULE)
        renamed.write({"name": "An outdated name"})
        self._migrate("18.0.1.3.0", MIGRATION_1_4)
        self.env.invalidate_all()
        for xmlid, (data, former) in proofs.items():
            with self.subTest(xmlid=xmlid):
                reference = self._in_file(xmlid, "reference", data)
                self.assertNotEqual(reference, former)
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).reference,
                    reference,
                )
        for xmlid in requirements:
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).achievement,
                    self._in_file(xmlid, "achievement", CONTROL),
                )
        self.assertEqual(
            renamed.name, self._in_file("req_sd_ctl_r27", "name", CONTROL)
        )

    def test_an_upgrade_to_1_4_marks_the_identifying_data_sweep_done(self):
        # SD-MON-R38 et SD-INV-R42 sont faits depuis la version 18.0.1.4.0 :
        # une base qui les garde à faire, avec leur écart, les reçoit faits
        # de la migration.
        cases = (("req_sd_mon_r38", MONITORING), ("req_sd_inv_r42", INVENTORY))
        requirements = {}
        for xmlid, _data in cases:
            requirements[xmlid] = self.env.ref("%s.%s" % (MODULE, xmlid))
            requirements[xmlid].write(
                {
                    "done": False,
                    "achievement": "An outdated way",
                    "missing": "An outdated gap",
                    "notes": "Origin: unit test missing.",
                }
            )
        self._migrate("18.0.1.3.0", MIGRATION_1_4)
        self.env.invalidate_all()
        for xmlid, data in cases:
            requirement = requirements[xmlid]
            with self.subTest(requirement=xmlid):
                self.assertTrue(requirement.done)
                self.assertFalse(requirement.missing)
                for field in ("achievement", "notes"):
                    self.assertEqual(
                        requirement[field], self._in_file(xmlid, field, data)
                    )
                self.assertTrue(requirement.test_ids)

    def test_an_upgrade_to_1_5_follows_the_renamed_contract_test(self):
        # Le contrat 1.5 renomme le test qui prouve SD-INV-R24, SD-CTL-R27
        # et SD-CTL-R66 : une base de la version 18.0.1.4.0, dont la
        # migration est déjà passée, cite encore le nom du contrat 1.4.
        proofs = {
            "test_sd_inv_r24_1": INVENTORY,
            "test_sd_ctl_r27_1": CONTROL,
            "test_sd_ctl_r66_1": CONTROL,
        }
        for xmlid in proofs:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {"reference": CONTRACT_1_4}
            )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env.invalidate_all()
        for xmlid, data in proofs.items():
            with self.subTest(xmlid=xmlid):
                reference = self._in_file(xmlid, "reference", data)
                self.assertNotEqual(reference, CONTRACT_1_4)
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).reference,
                    reference,
                )

    def test_an_upgrade_to_1_5_follows_the_deck_citations_of_the_texts(self):
        # Le texte d'un requis cite les tests du deck sous test/
        # d'ERPLibre sur une base de la version 18.0.1.4.0 : la migration
        # récrit ces citations sur place, retouche gardée, et laisse celles
        # des tests qu'ERPLibre garde.
        cases = (
            ("req_sd_deploy_r15", "achievement", ""),
            ("req_sd_plugin_r04", "achievement", " Edited by hand."),
            ("req_sd_plugin_r112", "missing", ""),
        )
        for xmlid, field, edit in cases:
            text = self._in_file(xmlid, field, REQUIREMENTS)
            self.assertIn("erplibre_streamdeck:tests/", text)
            former = text.replace(
                "erplibre_streamdeck:tests/test_entry_points.py",
                "erplibre:test/test_streamdeck_entry_points.py",
            ).replace("erplibre_streamdeck:tests/", "erplibre:test/")
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {field: former + edit}
            )
        kept = self.env.ref("%s.req_sd_deploy_r17" % MODULE)
        self.assertIn(
            "erplibre:test/test_streamdeck_entry_points.py::TestMakefile",
            kept.achievement,
        )
        before = kept.achievement
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env.invalidate_all()
        for xmlid, field, edit in cases:
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid))[field],
                    self._in_file(xmlid, field, REQUIREMENTS) + edit,
                )
        self.assertEqual(kept.achievement, before)

    def test_an_upgrade_to_1_5_names_the_deck_link_of_an_event(self):
        # SD-INV-R09 dit depuis la version 18.0.1.5.0 comment un événement
        # lie son deck : une base de la version 18.0.1.4.0 reçoit le texte
        # du fichier, son nom traduit rechargé du catalogue, et un autre
        # requis garde sa retouche.
        self.env["res.lang"]._activate_lang("fr_CA")
        requirement = self.env.ref("%s.req_sd_inv_r09" % MODULE)
        achievement = self._in_file("req_sd_inv_r09", "achievement")
        self.assertIn("device_readable", achievement)
        requirement.write(
            {"achievement": achievement.split("; the event form")[0] + "."}
        )
        edited = self.env.ref("%s.req_sd_inv_r10" % MODULE)
        edited.write({"achievement": "Edited by hand"})
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        self.assertEqual(requirement.achievement, achievement)
        name = self._in_file("req_sd_inv_r09", "name")
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        self.assertEqual(
            requirement.with_context(lang="fr_CA").name, french[name]
        )
        self.assertEqual(edited.achievement, "Edited by hand")
        self.assertIn(
            "test_an_event_links_its_deck_only_to_who_reads_it",
            " ".join(requirement.test_ids.mapped("reference")),
        )

    def test_an_upgrade_to_1_5_follows_the_deck_tests_to_their_repo(self):
        # Les tests du programme du deck ont quitté test/ d'ERPLibre pour
        # tests/ de leur dépôt : une base qui cite encore l'ancien chemin
        # reçoit le nouveau, et une preuve d'un autre dépôt garde le sien.
        proofs = {
            "test_sd_ctl_r43_7": CONTROL,
            "test_sd_service_r31_4": AUDIT_PROOFS,
        }
        for xmlid, data in proofs.items():
            reference = self._in_file(xmlid, "reference", data)
            self.assertTrue(reference.startswith("erplibre_streamdeck:"))
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {
                    "reference": reference.replace(
                        "erplibre_streamdeck:tests/", "erplibre:test/", 1
                    )
                }
            )
        other = self.env.ref("%s.test_sd_deploy_r45_2" % MODULE)
        other.write({"reference": GONE})
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env.invalidate_all()
        for xmlid, data in proofs.items():
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).reference,
                    self._in_file(xmlid, "reference", data),
                )
        self.assertEqual(other.reference, GONE)

    def test_an_upgrade_to_1_5_follows_the_stale_proofs(self):
        # Une base de la version 18.0.1.4.0 cite des tests qu'ERPLibre a
        # renommés ou retirés depuis : la preuve renommée suit son test, la
        # preuve retirée part, et son requis prend l'état du fichier, ses
        # textes absents du fichier vidés.
        renamed = self.env.ref("%s.test_sd_deploy_r45_1" % MODULE)
        renamed.write(
            {
                "reference": "erplibre:test/test_install_erplibre_home.py"
                "::LesRefus::test_a_package_manager_failure_exits_one"
            }
        )
        requirement = self.env.ref("%s.req_sd_grepo_r41" % MODULE)
        requirement.write(
            {
                "moscow": "must",
                "done": False,
                "achievement": "An outdated way",
                "missing": "An outdated gap",
            }
        )
        self.assertFalse(self._carried("test_sd_grepo_r41_1"))
        gone = self.env["devops.requirement.test"].create(
            {
                "requirement_id": requirement.id,
                "kind": "repo_unittest",
                "reference": "erplibre:test/test_install_erplibre_home.py"
                "::TestJeux::test_a_test_removed_since",
            }
        )
        self.env["ir.model.data"].create(
            {
                "module": MODULE,
                "name": "test_sd_grepo_r41_1",
                "model": gone._name,
                "res_id": gone.id,
                "noupdate": True,
            }
        )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env.invalidate_all()
        self.assertEqual(
            renamed.reference,
            self._in_file("test_sd_deploy_r45_1", "reference", AUDIT_PROOFS),
        )
        self.assertFalse(gone.exists())
        self.assertFalse(
            self.env.ref(
                "%s.test_sd_grepo_r41_1" % MODULE, raise_if_not_found=False
            )
        )
        self.assertEqual(requirement.moscow, "wont")
        self.assertTrue(requirement.done)
        self.assertFalse(requirement.achievement)
        self.assertFalse(requirement.missing)
        self.assertEqual(
            requirement.description,
            self._in_file("req_sd_grepo_r41", "description", REQUIREMENTS),
        )

    def test_an_upgrade_to_1_5_renames_what_the_code_no_longer_names(self):
        # Un requis qui nomme une constante ou un fichier que le code n'a
        # plus prend le nom du fichier, dans les deux langues ; un requis
        # dont la seule preuve ne le prouvait pas la perd et reçoit celle
        # du fichier, qui le prouve.
        self.env["res.lang"]._activate_lang("fr_CA")
        renamed = self.env.ref("%s.req_sd_rename_r28" % MODULE)
        renamed.with_context(lang="en_US").write(
            {"name": "CONTROLLER_REL in lib/deck-service.js stays"}
        )
        renamed.with_context(lang="fr_CA").write(
            {"name": "CONTROLLER_REL de lib/deck-service.js reste"}
        )
        reset = self.env.ref("%s.req_sd_grepo_r43" % MODULE)
        reset.write(
            {
                "done": False,
                "missing": "An outdated gap",
                "notes": "Origin: unit test missing.",
            }
        )
        self.assertFalse(self._carried("test_sd_grepo_r43_1"))
        self.env.ref("%s.test_sd_grepo_r43_2" % MODULE).unlink()
        unproven = self.env["devops.requirement.test"].create(
            {
                "requirement_id": reset.id,
                "kind": "repo_unittest",
                "reference": "erplibre:test/test_install_erplibre_home.py"
                "::TestPoseParRepo::test_a_synced_checkout_follows_main",
            }
        )
        self.env["ir.model.data"].create(
            {
                "module": MODULE,
                "name": "test_sd_grepo_r43_1",
                "model": unproven._name,
                "res_id": unproven.id,
                "noupdate": True,
            }
        )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        name = self._in_file("req_sd_rename_r28", "name", REQUIREMENTS)
        self.assertEqual(renamed.with_context(lang="en_US").name, name)
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        self.assertEqual(renamed.with_context(lang="fr_CA").name, french[name])
        self.assertFalse(unproven.exists())
        self.assertTrue(reset.done)
        self.assertFalse(reset.missing)
        for field in ("achievement", "notes"):
            self.assertEqual(
                reset[field],
                self._in_file("req_sd_grepo_r43", field, REQUIREMENTS),
            )
        proof = self.env.ref("%s.test_sd_grepo_r43_2" % MODULE)
        self.assertEqual(proof.requirement_id, reset)
        self.assertEqual(
            proof.reference,
            self._in_file("test_sd_grepo_r43_2", "reference", AUDIT_PROOFS),
        )

    def test_an_upgrade_to_1_5_follows_the_renamed_hand_over(self):
        # La passation d'ERPLibre et son test portent le nom du service
        # qu'ils arrêtent : une base de la version 18.0.1.4.0 qui cite
        # l'ancien nom reçoit le nouveau, dans la référence d'une preuve,
        # le texte d'un requis, retouche gardée, et son nom, dans les deux
        # langues.
        self.env["res.lang"]._activate_lang("fr_CA")

        def former(text):
            return text.replace(
                "erplibre_home_streamdeck_handover", "erplibre_home_handover"
            )

        proof = self.env.ref("%s.test_sd_service_r31_1" % MODULE)
        reference = self._in_file(
            "test_sd_service_r31_1", "reference", AUDIT_PROOFS
        )
        self.assertIn("test_erplibre_home_streamdeck_handover.py", reference)
        proof.write({"reference": former(reference)})
        cases = (
            ("req_sd_gsplit_r43", "achievement", " Edited by hand."),
            ("req_sd_service_r88", "achievement", ""),
        )
        for xmlid, field, edit in cases:
            text = self._in_file(xmlid, field, REQUIREMENTS)
            self.assertIn("erplibre_home_streamdeck_handover", text)
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {field: former(text) + edit}
            )
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        named = self.env.ref("%s.req_sd_grepo_r17" % MODULE)
        name = self._in_file("req_sd_grepo_r17", "name", REQUIREMENTS)
        self.assertIn("erplibre_home_streamdeck_handover", french[name])
        named.with_context(lang="en_US").write({"name": former(name)})
        named.with_context(lang="fr_CA").write({"name": former(french[name])})
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        self.assertEqual(proof.reference, reference)
        for xmlid, field, edit in cases:
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid))[field],
                    self._in_file(xmlid, field, REQUIREMENTS) + edit,
                )
        self.assertEqual(named.with_context(lang="en_US").name, name)
        self.assertEqual(named.with_context(lang="fr_CA").name, french[name])

    def test_an_upgrade_to_1_5_follows_the_pattern_rule_of_the_games(self):
        # ERPLibre lance chaque jeu par une seule règle à motif, à travers
        # la passation : une base de la version 18.0.1.4.0 cite les tests
        # make d'une cible par jeu. La preuve suit le test renommé, le texte
        # d'un requis aussi, retouche gardée, et le risque ouvert que la
        # règle ferme devient fait, ses preuves posées, dans les deux
        # langues.
        self.env["res.lang"]._activate_lang("fr_CA")
        former = (
            "erplibre:test/test_streamdeck_entry_points.py::"
            "TestMakefileUsesTheVenv::"
            "test_every_game_target_requires_the_games_guard"
        )
        proof = self.env.ref("%s.test_sd_grepo_r56_2" % MODULE)
        proof.write({"reference": former})
        cited = self.env.ref("%s.req_sd_grepo_r93" % MODULE)
        text = self._in_file("req_sd_grepo_r93", "achievement", REQUIREMENTS)
        current = former.replace(
            "test_every_game_target_requires_the_games_guard",
            "test_one_pattern_rule_runs_every_game_behind_the_guard",
        )
        self.assertIn(current, text)
        cited.write(
            {"achievement": text.replace(current, former) + " Edited by hand."}
        )
        risk = self.env.ref("%s.req_sd_service_r82" % MODULE)
        risk.with_context(lang="en_US").write(
            {
                "name": "Open risk: make streamdeck_<game> skips the"
                " hand-over and takes no lock",
                "done": False,
                "achievement": "Stated in the install guide.",
                "missing": "Open risk: a game target runs the game directly.",
                "notes": "Origin: documented only.",
            }
        )
        risk.with_context(lang="fr_CA").write(
            {
                "name": "Risque ouvert : make streamdeck_<game> contourne la"
                " passation et ne prend aucun verrou"
            }
        )
        self.env.ref("%s.test_sd_service_r82_1" % MODULE).unlink()
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        self.assertEqual(
            proof.reference,
            self._in_file("test_sd_grepo_r56_2", "reference", AUDIT_PROOFS),
        )
        self.assertEqual(cited.achievement, text + " Edited by hand.")
        name = self._in_file("req_sd_service_r82", "name", REQUIREMENTS)
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        self.assertEqual(risk.with_context(lang="en_US").name, name)
        self.assertEqual(risk.with_context(lang="fr_CA").name, french[name])
        self.assertTrue(risk.done)
        self.assertFalse(risk.missing)
        for field in ("achievement", "notes"):
            self.assertEqual(
                risk[field],
                self._in_file("req_sd_service_r82", field, REQUIREMENTS),
            )
        restored = self.env.ref("%s.test_sd_service_r82_1" % MODULE)
        self.assertEqual(restored.requirement_id, risk)
        self.assertEqual(
            restored.reference,
            self._in_file("test_sd_service_r82_1", "reference", AUDIT_PROOFS),
        )

    def test_an_upgrade_to_1_5_proves_the_bundle_checker_again(self):
        # Les tests du vérificateur de bundle sont dans test/ d'ERPLibre :
        # une base de la version 18.0.1.4.0 qui tient ces requis pour à
        # faire, sans preuve, les reçoit faits, leurs preuves posées.
        proofs = {
            "req_sd_bundle_r05": [
                "test_sd_bundle_r05_%d" % n for n in (1, 2, 3, 4)
            ],
            "req_sd_bundle_r05b": [
                "test_sd_bundle_r05b_%d" % n for n in (1, 2)
            ],
        }
        for xmlid, lines in proofs.items():
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {
                    "done": False,
                    "missing": "No test pins the bundle checker.",
                    "notes": "Origin: unit test missing.",
                }
            )
            for line in lines:
                self.assertTrue(self._carried(line), line)
                proof = self.env.ref(
                    "%s.%s" % (MODULE, line), raise_if_not_found=False
                )
                if proof:
                    proof.unlink()
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env.invalidate_all()
        for xmlid, lines in proofs.items():
            with self.subTest(xmlid=xmlid):
                requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
                self.assertTrue(requirement.done)
                self.assertFalse(requirement.missing)
                self.assertEqual(
                    requirement.notes,
                    self._in_file(xmlid, "notes", REQUIREMENTS),
                )
                for line in lines:
                    proof = self.env.ref("%s.%s" % (MODULE, line))
                    self.assertEqual(proof.requirement_id, requirement)
                    self.assertEqual(
                        proof.reference,
                        self._in_file(line, "reference", AUDIT_PROOFS),
                    )

    def test_an_upgrade_to_1_5_puts_the_plain_clone_install_out_of_scope(
        self,
    ):
        # La pose des jeux par repo n'a ni clone simple ni
        # streamdeck_games_to_repo.sh : une base de la version 18.0.1.4.0
        # qui tient leurs requis pour à faire les reçoit hors périmètre,
        # leur raison dans la description, dans les deux langues, et sans
        # preuve.
        self.env["res.lang"]._activate_lang("fr_CA")
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        cases = {"req_sd_grepo_r40": "test_sd_grepo_r40_1"}
        cases["req_sd_grepo_r70"] = None
        for xmlid, line in cases.items():
            requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
            requirement.with_context(lang="en_US").write(
                {
                    "name": "A step of the plain clone install",
                    "description": False,
                    "moscow": "must",
                    "devsecops_stage": "test",
                    "done": False,
                    "missing": "No test pins this requirement.",
                    "notes": "Origin: unit test missing.",
                }
            )
            if line:
                self.assertFalse(self._carried(line))
                proof = self.env["devops.requirement.test"].create(
                    {
                        "requirement_id": requirement.id,
                        "kind": "repo_unittest",
                        "reference": "erplibre:test/test_install_erplibre"
                        "_home.py::TestPoseParRepo"
                        "::test_the_games_are_posed_like_the_deck",
                    }
                )
                self.env["ir.model.data"].create(
                    {
                        "module": MODULE,
                        "name": line,
                        "model": proof._name,
                        "res_id": proof.id,
                        "noupdate": True,
                    }
                )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        for xmlid in cases:
            with self.subTest(xmlid=xmlid):
                requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
                for field in ("name", "description"):
                    text = self._in_file(xmlid, field, REQUIREMENTS)
                    self.assertEqual(
                        requirement.with_context(lang="en_US")[field], text
                    )
                    self.assertEqual(
                        requirement.with_context(lang="fr_CA")[field],
                        french[text],
                    )
                self.assertEqual(requirement.moscow, "wont")
                self.assertEqual(requirement.devsecops_stage, "plan")
                self.assertTrue(requirement.done)
                self.assertFalse(requirement.missing)
                self.assertFalse(requirement.test_ids)

    def test_an_upgrade_to_1_5_closes_the_grepo_requirements_by_their_tests(
        self,
    ):
        # Une base de la version 18.0.1.4.0 tient pour à faire des requis
        # SD-GREPO que les tests de la pose des jeux, des jeux et de
        # l'extension prouvent désormais, nomme un risque qui n'est plus
        # celui du code et cite le test d'une clé game_<id> qu'ERPLibre n'a
        # plus : chacun prend le texte et l'état du fichier, ses noms dans
        # les deux langues, et ses preuves posées.
        self.env["res.lang"]._activate_lang("fr_CA")
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        named = ("req_sd_grepo_r03", "req_sd_grepo_r86", "req_sd_gsplit_r26")
        for xmlid in named:
            requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
            requirement.with_context(lang="en_US").write(
                {"name": "An outdated name", "done": False}
            )
            requirement.with_context(lang="fr_CA").write(
                {"name": "Un nom dépassé"}
            )
        texts = ("req_sd_grepo_r03", "req_sd_grepo_r91", "req_sd_grepo_r87")
        for xmlid in texts:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {
                    "done": False,
                    "achievement": "An outdated way",
                    "missing": "An outdated gap",
                }
            )
        proofs = (
            "test_sd_grepo_r03_1",
            "test_sd_grepo_r03_2",
            "test_sd_grepo_r91_6",
            "test_sd_grepo_r91_7",
            "test_sd_grepo_r91_8",
            "test_sd_gsplit_r26_2",
        )
        for xmlid in proofs:
            self.env.ref("%s.%s" % (MODULE, xmlid)).unlink()
        stale = self.env.ref("%s.test_sd_gsplit_r26_1" % MODULE)
        stale.write(
            {
                "reference": "erplibre:test/test_streamdeck_entry_points.py"
                "::TestTodoGamesLauncher"
                "::test_a_game_is_described_by_its_file_name_key"
            }
        )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        for xmlid in named:
            with self.subTest(xmlid=xmlid):
                requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
                name = self._in_file(xmlid, "name", REQUIREMENTS)
                self.assertEqual(
                    requirement.with_context(lang="en_US").name, name
                )
                self.assertEqual(
                    requirement.with_context(lang="fr_CA").name, french[name]
                )
        done = self.env.ref("%s.req_sd_grepo_r91" % MODULE)
        self.assertTrue(done.done)
        self.assertFalse(done.missing)
        manual = self.env.ref("%s.req_sd_grepo_r87" % MODULE)
        self.assertFalse(manual.done)
        self.assertFalse(manual.achievement)
        self.assertEqual(
            manual.missing,
            self._in_file("req_sd_grepo_r87", "missing", REQUIREMENTS),
        )
        risk = self.env.ref("%s.req_sd_grepo_r86" % MODULE)
        self.assertTrue(risk.done)
        self.assertFalse(risk.missing)
        self.assertEqual(
            risk.achievement,
            self._in_file("req_sd_grepo_r86", "achievement", REQUIREMENTS),
        )
        for xmlid in proofs + ("test_sd_gsplit_r26_1",):
            with self.subTest(xmlid=xmlid):
                proof = self.env.ref("%s.%s" % (MODULE, xmlid))
                self.assertEqual(
                    proof.reference,
                    self._in_file(xmlid, "reference", AUDIT_PROOFS),
                )
                requirement = self._in_file_ref(xmlid, "requirement_id")
                self.assertEqual(
                    proof.requirement_id,
                    self.env.ref("%s.%s" % (MODULE, requirement)),
                )

    @staticmethod
    def _in_file_ref(xmlid, field, data=AUDIT_PROOFS):
        """La `ref` du champ `field` du record `xmlid` de `data`."""
        [node] = etree.parse(file_path(data)).xpath(
            "//record[@id=$xmlid]/field[@name=$field]",
            xmlid=xmlid,
            field=field,
        )
        return node.get("ref")

    def test_an_upgrade_to_1_5_names_the_manager_out_of_the_group(self):
        # Un gestionnaire nommé sorti du groupe des gestionnaires ne reçoit
        # rien, comme un gestionnaire archivé : une base de la version
        # 18.0.1.4.0 reçoit le requis qui le dit, dans les deux langues.
        self.env["res.lang"]._activate_lang("fr_CA")
        requirement = self.env.ref("%s.req_sd_mon_r19" % MODULE)
        requirement.with_context(lang="en_US").write(
            {
                "name": "A manager archived since gets nothing",
                "achievement": "_named_manager drops an archived manager.",
            }
        )
        requirement.with_context(lang="fr_CA").write(
            {"name": "Un gestionnaire archivé depuis ne reçoit rien"}
        )
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        name = self._in_file("req_sd_mon_r19", "name", MONITORING)
        self.assertIn("manager group", name)
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        self.assertEqual(requirement.with_context(lang="en_US").name, name)
        self.assertEqual(
            requirement.with_context(lang="fr_CA").name, french[name]
        )
        self.assertEqual(
            requirement.achievement,
            self._in_file("req_sd_mon_r19", "achievement", MONITORING),
        )

    @staticmethod
    def _file_value(xmlid, field, data):
        """The value of the field `field` of the record `xmlid` of `data`,
        its eval read as a literal, or False when the record does not
        carry the field."""
        nodes = etree.parse(file_path(data)).xpath(
            "//record[@id=$xmlid]/field[@name=$field]",
            xmlid=xmlid,
            field=field,
        )
        if not nodes:
            return False
        if nodes[0].get("eval") is not None:
            return ast.literal_eval(nodes[0].get("eval"))
        return nodes[0].text

    @staticmethod
    def _carried(xmlid, data=AUDIT_PROOFS):
        """True when `data` still carries the record `xmlid`."""
        return bool(
            etree.parse(file_path(data)).xpath("//record[@id=$x]", x=xmlid)
        )

    @staticmethod
    def _proofs_in_files():
        """XML id -> reference of every proof that the data files of the
        module carry."""
        manifest = file_path("%s/__manifest__.py" % MODULE)
        with open(manifest) as handle:
            data = ast.literal_eval(handle.read())["data"]
        proofs = {}
        for name in data:
            root = etree.parse(file_path("%s/%s" % (MODULE, name)))
            for record in root.xpath(
                "//record[@model='devops.requirement.test']"
            ):
                proofs[record.get("id")] = record.xpath(
                    "string(field[@name='reference'])"
                )
        return proofs

    def _as_pushed_at_1_5(self):
        """Put the base in the state of an install of the first pushed
        18.0.1.5.0: a requirement put out of scope since still to do, a
        proof removed since still present, a proof citing a make test
        under its former name, the manual check of SD-GREPO-R90 without
        its warning, the requirements of CHANGED_SINCE_1_5 as they were
        then, without the proofs of PROVED_SINCE_1_5, and a hand edit of
        a record no migration names."""
        self.env["res.lang"]._activate_lang("fr_CA")
        plain = self.env.ref("%s.req_sd_grepo_r40" % MODULE)
        plain.with_context(lang="en_US").write(
            {
                "name": "An outdated name",
                "moscow": "must",
                "devsecops_stage": "test",
                "done": False,
                "missing": "An outdated gap",
            }
        )
        plain.with_context(lang="fr_CA").write({"name": "Un nom dépassé"})
        removed = self.env["devops.requirement.test"].create(
            {
                "requirement_id": plain.id,
                "kind": "repo_unittest",
                "reference": "erplibre:test/test_gone.py::TestGone::test_gone",
            }
        )
        self.env["ir.model.data"].create(
            {
                "module": MODULE,
                "name": "test_sd_grepo_r40_1",
                "model": removed._name,
                "res_id": removed.id,
                "noupdate": True,
            }
        )
        self.env.ref("%s.test_sd_grepo_r56_2" % MODULE).write(
            {
                "reference": "erplibre:test/test_streamdeck_entry_points.py"
                "::TestMakefileUsesTheVenv"
                "::test_every_game_target_requires_the_games_guard"
            }
        )
        self.env.ref("%s.req_sd_grepo_r90" % MODULE).write(
            {"missing": "Manual check: run make streamdeck_<id>, play."}
        )
        for xmlid in CHANGED_SINCE_1_5:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {
                    "done": False,
                    "devsecops_stage": "code",
                    "achievement": "An outdated way",
                    "missing": "An outdated gap",
                    "notes": "Origin: violated.",
                }
            )
        for xmlid in PROVED_SINCE_1_5:
            self.env.ref("%s.%s" % (MODULE, xmlid)).unlink()
        self.env.ref("%s.req_sd_inv_r10" % MODULE).with_context(
            lang="en_US"
        ).write({"name": "Edited by hand"})

    def _assert_as_the_files(self):
        """The records that _as_pushed_at_1_5 changed are those of the
        data files, the hand edit kept, and the proofs of the module are
        those of the files, one for one."""
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        plain = self.env.ref("%s.req_sd_grepo_r40" % MODULE)
        name = self._in_file("req_sd_grepo_r40", "name", REQUIREMENTS)
        self.assertEqual(plain.with_context(lang="en_US").name, name)
        self.assertEqual(plain.with_context(lang="fr_CA").name, french[name])
        self.assertEqual(plain.moscow, "wont")
        self.assertEqual(plain.devsecops_stage, "plan")
        self.assertTrue(plain.done)
        self.assertFalse(plain.missing)
        self.assertFalse(
            self.env.ref(
                "%s.test_sd_grepo_r40_1" % MODULE, raise_if_not_found=False
            )
        )
        self.assertEqual(
            self.env.ref("%s.req_sd_grepo_r90" % MODULE).missing,
            self._file_value("req_sd_grepo_r90", "missing", REQUIREMENTS),
        )
        for xmlid, data in CHANGED_SINCE_1_5.items():
            requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
            for field in LOADED_FIELDS:
                with self.subTest(xmlid=xmlid, field=field):
                    self.assertEqual(
                        requirement[field],
                        self._file_value(xmlid, field, data),
                    )
        self.assertEqual(
            self.env.ref("%s.req_sd_inv_r10" % MODULE)
            .with_context(lang="en_US")
            .name,
            "Edited by hand",
        )
        data = self.env["ir.model.data"].search(
            [
                ("module", "=", MODULE),
                ("model", "=", "devops.requirement.test"),
            ]
        )
        loaded = {
            record.name: self.env["devops.requirement.test"]
            .browse(record.res_id)
            .reference
            for record in data
        }
        self.assertEqual(loaded, self._proofs_in_files())

    def test_an_upgrade_to_1_6_puts_the_device_page_out_of_scope(self):
        # Le menu device suit les decks par la surveillance USB du service
        # d'inventaire : une base de la version 18.0.1.5.0 qui tient la page
        # Device des préférences et la minuterie device-auto-refresh-sec
        # pour faites les reçoit hors périmètre, leur raison dans la
        # description, dans les deux langues, et sans preuve. Les sélecteurs
        # de dossiers des pages Pencil et Sync reçoivent leurs preuves, et
        # les preuves des tests renommés suivent leur nouveau nom.
        self.env["res.lang"]._activate_lang("fr_CA")
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        page = self.env.ref("%s.req_sd_ext_r92" % MODULE)
        page.with_context(lang="en_US").write(
            {
                "name": "The Device preferences page lists the decks",
                "description": False,
                "moscow": "must",
                "devsecops_stage": "test",
                "done": True,
                "achievement": "An outdated way",
            }
        )
        page.with_context(lang="fr_CA").write(
            {"name": "La page Périphérique liste les decks"}
        )
        self.assertFalse(self._carried("test_sd_ext_r92_1"))
        removed = self.env["devops.requirement.test"].create(
            {
                "requirement_id": page.id,
                "kind": "node_test",
                "reference": "erplibre-home-gnome-extension:test/unit/"
                "prefs.test.js::the Device page lists the decks",
            }
        )
        self.env["ir.model.data"].create(
            {
                "module": MODULE,
                "name": "test_sd_ext_r92_1",
                "model": removed._name,
                "res_id": removed.id,
                "noupdate": True,
            }
        )
        renamed = ("req_sd_ext_r13", "req_sd_ext_r86", "req_sd_ext_r90")
        renamed += ("req_sd_ext_r94",)
        for xmlid in renamed:
            requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
            requirement.with_context(lang="en_US").write(
                {"name": "An outdated name", "achievement": "An outdated way"}
            )
            requirement.with_context(lang="fr_CA").write(
                {"name": "Un nom dépassé"}
            )
        self.env.ref("%s.req_sd_ext_r91" % MODULE).write(
            {"achievement": "An outdated way"}
        )
        added = (
            "test_sd_ext_r86_2",
            "test_sd_ext_r91_3",
            "test_sd_ext_r91_4",
            "test_sd_ext_r94_3",
        )
        for xmlid in added:
            self.env.ref("%s.%s" % (MODULE, xmlid)).unlink()
        stale = {
            "test_sd_ext_r86_1": AUDIT_PROOFS,
            "test_sd_ext_r90_1": AUDIT_PROOFS,
            "test_sd_inv_r12_2": INVENTORY,
        }
        for xmlid in stale:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {
                    "reference": "erplibre-home-gnome-extension:test/unit/"
                    "prefs.test.js::a test renamed since"
                }
            )
        self._migrate("18.0.1.5.0", MIGRATION_1_6)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        for field in ("name", "description"):
            text = self._in_file("req_sd_ext_r92", field, REQUIREMENTS)
            self.assertEqual(page.with_context(lang="en_US")[field], text)
            self.assertEqual(
                page.with_context(lang="fr_CA")[field], french[text]
            )
        self.assertEqual(page.moscow, "wont")
        self.assertEqual(page.devsecops_stage, "plan")
        self.assertTrue(page.done)
        self.assertFalse(page.achievement)
        self.assertFalse(page.missing)
        self.assertFalse(page.test_ids)
        self.assertFalse(
            self.env.ref(
                "%s.test_sd_ext_r92_1" % MODULE, raise_if_not_found=False
            )
        )
        for xmlid in renamed:
            with self.subTest(xmlid=xmlid):
                requirement = self.env.ref("%s.%s" % (MODULE, xmlid))
                name = self._in_file(xmlid, "name", REQUIREMENTS)
                self.assertEqual(
                    requirement.with_context(lang="en_US").name, name
                )
                self.assertEqual(
                    requirement.with_context(lang="fr_CA").name, french[name]
                )
        for xmlid in ("req_sd_ext_r86", "req_sd_ext_r91", "req_sd_ext_r94"):
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).achievement,
                    self._in_file(xmlid, "achievement", REQUIREMENTS),
                )
        proofs = dict.fromkeys(added, AUDIT_PROOFS)
        proofs.update(stale)
        for xmlid, data in proofs.items():
            with self.subTest(xmlid=xmlid):
                proof = self.env.ref("%s.%s" % (MODULE, xmlid))
                self.assertEqual(
                    proof.reference, self._in_file(xmlid, "reference", data)
                )
                self.assertEqual(
                    proof.requirement_id,
                    self.env.ref(
                        "%s.%s"
                        % (
                            MODULE,
                            self._in_file_ref(xmlid, "requirement_id", data),
                        )
                    ),
                )

    def test_an_upgrade_to_1_6_scans_on_open_only_past_the_hour(self):
        # Le menu réseau ne lance une analyse à l'ouverture que si la
        # dernière date de plus d'une heure, et Refresh scan analyse
        # toujours : une base de la version 18.0.1.5.0 qui tient
        # SD-EXT-R73 pour une analyse à chaque ouverture reçoit son nouveau
        # nom et sa description dans les deux langues, la preuve renommée
        # suit son test, et les preuves des tests ajoutés sont créées.
        self.env["res.lang"]._activate_lang("fr_CA")
        french = {
            entry.msgid: entry.msgstr
            for entry in polib.pofile(file_path("%s/i18n/fr_CA.po" % MODULE))
        }
        scan = self.env.ref("%s.req_sd_ext_r73" % MODULE)
        scan.with_context(lang="en_US").write(
            {
                "name": "The scan runs when the menu opens",
                "description": False,
                "achievement": "An outdated way",
            }
        )
        scan.with_context(lang="fr_CA").write(
            {"name": "L'analyse s'exécute à l'ouverture du menu"}
        )
        sync = self.env.ref("%s.req_sd_ext_r94" % MODULE)
        sync.with_context(lang="en_US").write(
            {"name": "An outdated name", "achievement": "An outdated way"}
        )
        sync.with_context(lang="fr_CA").write({"name": "Un nom dépassé"})
        cited = ("req_sd_ext_r74", "req_sd_ext_r76", "req_sd_ext_r91")
        cited += ("req_sd_ext_r115",)
        for xmlid in cited:
            self.env.ref("%s.%s" % (MODULE, xmlid)).write(
                {"achievement": "An outdated way"}
            )
        self.env.ref("%s.test_sd_ext_r73_1" % MODULE).write(
            {
                "reference": "erplibre-home-gnome-extension:test/unit/"
                "network.test.js::opening the menu starts a scan"
            }
        )
        added = tuple("test_sd_ext_r73_%d" % i for i in range(2, 9))
        added += (
            "test_sd_ext_r74_2",
            "test_sd_ext_r76_2",
            "test_sd_ext_r91_5",
            "test_sd_ext_r94_4",
        )
        for xmlid in added:
            self.env.ref("%s.%s" % (MODULE, xmlid)).unlink()
        self._migrate("18.0.1.5.0", MIGRATION_1_6)
        self.env["ir.module.module"]._load_module_terms([MODULE], ["fr_CA"])
        self.env.invalidate_all()
        for field in ("name", "description"):
            with self.subTest(field=field):
                text = self._in_file("req_sd_ext_r73", field, REQUIREMENTS)
                self.assertEqual(scan.with_context(lang="en_US")[field], text)
                self.assertEqual(
                    scan.with_context(lang="fr_CA")[field], french[text]
                )
        self.assertIn("hour", scan.name)
        self.assertIn("network-open-scan-age-sec", scan.description)
        name = self._in_file("req_sd_ext_r94", "name", REQUIREMENTS)
        self.assertEqual(sync.with_context(lang="en_US").name, name)
        self.assertEqual(sync.with_context(lang="fr_CA").name, french[name])
        for xmlid in ("req_sd_ext_r73", "req_sd_ext_r94") + cited:
            with self.subTest(xmlid=xmlid):
                self.assertEqual(
                    self.env.ref("%s.%s" % (MODULE, xmlid)).achievement,
                    self._in_file(xmlid, "achievement", REQUIREMENTS),
                )
        for xmlid in ("test_sd_ext_r73_1",) + added:
            with self.subTest(xmlid=xmlid):
                proof = self.env.ref("%s.%s" % (MODULE, xmlid))
                self.assertEqual(
                    proof.reference,
                    self._in_file(xmlid, "reference", AUDIT_PROOFS),
                )
                self.assertEqual(
                    proof.requirement_id,
                    self.env.ref(
                        "%s.%s"
                        % (MODULE, self._in_file_ref(xmlid, "requirement_id"))
                    ),
                )

    def test_an_upgrade_from_1_5_brings_the_base_to_the_data_files(self):
        # Une base installée du premier 18.0.1.5.0 poussé ne repasse jamais
        # par la migration 18.0.1.5.0, qui a grandi depuis : la migration
        # 18.0.1.6.0 la refait, et la base finit comme une installation
        # neuve, retouche à la main comprise.
        self._as_pushed_at_1_5()
        self._migrate("18.0.1.5.0", MIGRATION_1_6)
        self._assert_as_the_files()

    def test_an_upgrade_from_1_4_runs_both_and_ends_as_the_data_files(self):
        # Une base de la version 18.0.1.4.0 passe par les deux migrations,
        # l'une après l'autre comme Odoo les lance : la seconde refait la
        # première sans rien en défaire.
        self._as_pushed_at_1_5()
        self._migrate("18.0.1.4.0", MIGRATION_1_5)
        self._migrate("18.0.1.4.0", MIGRATION_1_6)
        self._assert_as_the_files()

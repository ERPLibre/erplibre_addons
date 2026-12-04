<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre — Stream Deck requirements

The requirements of the ERPLibre Stream Deck — the deck programs, the GNOME
extension ERPLibre Home, its installation, the games and the mobile plugin —
as `devops.requirement` records, each with the repository tests that prove
it. They come from the audit of the Stream Deck design specifications, row
by row, and from the designs of the Odoo inventory, of its monitoring and
of its control of the deck settings and of the key layout, and live here
instead of in a document.

The module depends on `erplibre_streamdeck` and `erplibre_devops_requirement`,
and adds no model, no view and no menu: the requirements show in the
Requirements application, under thirteen domains whose code starts with
`sd_`.

## What the data holds

| Audit row | Requirement |
|---|---|
| covered, or a unit test added since | done, with a proof line per test |
| no unit test yet | to do; *What is missing* says so |
| checked by a long test | done, with a proof of kind *Long test* |
| long test to write | to do; *What is missing* says what the long test must check |
| non-goal, out of scope | MoSCoW *Won't*, done, the reason in the description |
| design decision | MoSCoW *Should*, *Non-functional*, done, the reason in *Achievement* |
| open question, open risk, follow-up | MoSCoW *Should*, to do; *What is missing* says what is left |
| security invariant | MoSCoW *Must*, type *Security*, *Security relevant* |
| proof in another repository | done with a proof line per test of that repository; else to do, *What is missing* names the repository |
| violated | to do, stage *Develop*; *What is missing* describes the gap |

*Achievement* and *What is missing* name files and tests in the same
`<repository>:<path>` form as the proofs below, so each pointer resolves in
its own repository. A done requirement leaves *What is missing* empty. A
requirement that protects a secret, an access or a file mode is of type
*Security* and marked *Security relevant*.

*Notes* opens on the origin of the requirement: what the audit found for
its row.

| Origin | Meaning |
|---|---|
| covered by a test | a test of a repository already proved it |
| unit test missing | no unit test proved it |
| long test needed | only the long test, in virtual machines with a GNOME session, can check it |
| documented only | the design states it: a decision, a rule or a non-goal |
| proof in another repository | its test belongs to the games or the mobile repository |
| violated | the code did not hold it |

What follows the origin says what holds the requirement: *a unit test
pins it*, *an existing test covers it*, *its unit test shows the
violation*.

Each requirement carries a stable code `SD-<DOMAIN>-R<row>`, for example
`SD-DEFECTS-R02`. The data is loaded **once**: it is `noupdate`, so a
requirement edited by hand keeps its edit when the module is updated. The
exception is a requirement whose text a new version rewrites: the
migration of that version loads it again from its file, as it does a
proof whose reference changed, and its French comes back from the catalog.

## The Inventory domain

The domain *Inventory* (`sd_inv`, file `data/requirement_inventory.xml`)
holds the requirements of the Odoo inventory of the workstations and their
decks: one per decision, non-goal and anti-goal of its design, coded
`SD-INV-R<nn>`. Its proofs are Odoo tests of `erplibre_streamdeck`, Node
tests of the extension and unit tests of ERPLibre. A decision the code does
not hold yet stays to do, stage *Develop*, and *What is missing* describes
the gap. A requirement whose guarantee rests on another one lists it under
*Depends on*, and stays to do, naming it in *What is missing*, as long as
that one is not done.

The test `tests/test_requirement_inventory.py` checks that each proof names
a test that exists: an Odoo test is imported and must run under
`--test-tags /<module>`; inside an ERPLibre checkout, a test of the
extension, of the deck program or of ERPLibre must be in the committed
tree of its repository, the extension cloned under
`script/gnome-extension/erplibre_home` and the deck program under
`script/stream_deck/deck` (that check is skipped for a repository that is
not cloned there). A Node test declared in a
`for … of` loop over a literal array is named once per value of the loop;
a name the loop does not produce is not a test. Each test of the five
inventory test files of `erplibre_streamdeck` proves at least one
requirement.

The test `tests/test_requirement_proofs.py` holds every proof of the
module, of every domain, to the same rules. The games and the mobile
application are read from their clones under `script/stream_deck/games`
and `mobile/erplibre_home_mobile`. A proof of kind *Long test* names the
command or a check of a stage of the `ETAPES` of its file, the name the
long test gives its verdict. A mobile proof names a vitest test by its
`describe` names and its own joined by ` > `
(`erplibre_home_mobile:src/__tests__/<file>.test.ts::<describe> > <test>`),
or a JUnit `@Test` method by `<Class>::<method>`; a variant (`it.each`,
`describe.skip`, …) or a computed name names no test.

## The Monitoring domain

The domain *Monitoring* (`sd_mon`, file `data/requirement_monitoring.xml`)
holds the requirements of the monitoring of the workstations and their
decks: one per user decision, design choice, Odoo-side item, non-goal and
anti-goal of its design, coded `SD-MON-R<nn>`, apart from the inventory so
that each part of the work is checked on its own. Its proofs are Odoo
tests of `erplibre_streamdeck`. A design decision that no Odoo test can
hold, such as a locked workstation counted as silent, is done without a
proof, MoSCoW *Should*, *Non-functional*, its reason in *Achievement*. A
gap the code still has stays to do and *What is missing* describes it. A
requirement whose guarantee rests on another one lists it under *Depends
on*, and stays to do, naming it in *What is missing*, as long as that one
is not done.

The test `tests/test_requirement_monitoring.py` checks that each proof
names an Odoo test that runs under `--test-tags /<module>`, that each test
of the files `test_streamdeck_monitor*.py` and `test_streamdeck_settings.py`
of `erplibre_streamdeck` proves at least one requirement, that the
requirements still to do are exactly those it names, and that none is done
while one it depends on is not.

## The Control domain

The domain *Control* (`sd_ctl`, file `data/requirement_control.xml`) holds
the requirements of the control of the deck by Odoo, the third lot: one
per user decision, design choice and anti-goal of its design, coded
`SD-CTL-R<nn>`. `SD-CTL-R01` to `R49` cover the settings, the first part
of the lot; `SD-CTL-R50` to `R71` the key layout, the second part, whose
tests also prove four anti-goals of the first. Its proofs are Odoo tests
of `erplibre_streamdeck`, Node tests of the extension and unit tests of
ERPLibre, since the configuration crosses the three repositories.

The test `tests/test_requirement_control.py` checks that each proof names
a test that exists, under the same rules as the inventory; that each test
of the files `test_streamdeck_config*.py` and
`test_streamdeck_key_layout.py` of `erplibre_streamdeck` proves at least
one requirement; that the tests holding the review points of the
lot are cited; and that the requirements still to do are exactly those it
names.

## Proofs and verdicts

A proof line is a `devops.requirement.test` whose reference names a test of
a repository:

```text
<repository>:<path>::<test id>
```

| Kind | Repository | Test id | Example |
|---|---|---|---|
| Repository unit test | `erplibre`, `erplibre_streamdeck`, `erplibre-home-gnome-extension`, `streamdeck_game`, `erplibre_home_mobile` (JUnit, `.java`) | `Class::method` | `erplibre_streamdeck:tests/test_deck_lock.py::LaCommandeSousVerrou::test_a_busy_deck_runs_nothing_and_exits_two` |
| Node test | `erplibre-home-gnome-extension`, `erplibre_home_mobile` (vitest, `.test.ts`) | the test name; for vitest, its `describe` names and its own joined by ` > ` | `erplibre-home-gnome-extension:test/unit/deck-service.test.js::restart goes through the unit only when it exists` |
| Long test | `erplibre` | the check name | `erplibre:long_test/install_erplibre_home.py::extension-indicators` |
| Python test | an Odoo module | its dotted path | `odoo.addons.erplibre_streamdeck.tests.test_streamdeck_access.TestStreamdeckAccess.test_the_manager_reads_the_whole_fleet` |

A Python test is an Odoo test, named by the dotted path of its method:
`script/test/odoo_test_report.py --modules erplibre_streamdeck` of ERPLibre
runs the module's tests on a throwaway database and pushes their verdicts.

A test runner pushes its verdict with the reference alone, through
`record_result_by_reference` of `erplibre_devops_requirement`, as a user of
the runner group:

<!-- [fr] -->

# ERPLibre — requis du Stream Deck

Les requis du Stream Deck d'ERPLibre — les programmes du deck, l'extension
GNOME ERPLibre Home, son installation, les jeux et le plugin mobile — en
enregistrements `devops.requirement`, chacun avec les tests de dépôt qui le
prouvent. Ils viennent de l'audit des spécifications de conception du Stream
Deck, ligne par ligne, et des conceptions de l'inventaire Odoo, de sa
surveillance et de son pilotage des réglages du deck et de la disposition
des touches, et vivent ici plutôt que dans un document.

Le module dépend de `erplibre_streamdeck` et de
`erplibre_devops_requirement`, et n'ajoute aucun modèle, aucune vue ni aucun
menu : les requis s'affichent dans l'application Requis, sous treize domaines
dont le code commence par `sd_`.

## Ce que portent les données

| Ligne d'audit | Requis |
|---|---|
| couverte, ou un test unitaire ajouté depuis | fait, une ligne de preuve par test |
| encore sans test unitaire | à faire ; *Ce qui manque* le dit |
| vérifiée par un test long | fait, une preuve de sorte *Test long* |
| test long à écrire | à faire ; *Ce qui manque* dit ce que le test long doit vérifier |
| non-objectif, hors périmètre | MoSCoW *Ne fera pas*, fait, la raison dans la description |
| décision de conception | MoSCoW *Devrait*, *Non fonctionnel*, fait, la raison dans *Réalisation* |
| question ouverte, risque ouvert, suite | MoSCoW *Devrait*, à faire ; *Ce qui manque* dit ce qui reste |
| invariant de sécurité | MoSCoW *Doit*, type *Sécurité*, *Touche la sécurité* |
| preuve dans un autre dépôt | fait, une ligne de preuve par test de ce dépôt ; sinon à faire, *Ce qui manque* nomme le dépôt |
| enfreinte | à faire, étape *Développement* ; *Ce qui manque* décrit l'écart |

*Réalisation* et *Ce qui manque* nomment fichiers et tests sous la même
forme `<dépôt>:<chemin>` que les preuves ci-dessous : chaque renvoi se
résout dans son propre dépôt. Un requis fait laisse *Ce qui manque* vide.
Un requis qui protège un secret, un accès ou le mode d'un fichier est de
type *Sécurité* et marqué *Touche la sécurité*.

*Notes* s'ouvre sur l'origine du requis, ce que l'audit a trouvé pour sa
ligne. Le libellé reste en anglais, comme tout le champ :

| Origine | Sens |
|---|---|
| covered by a test | un test d'un dépôt le prouvait déjà |
| unit test missing | aucun test unitaire ne le prouvait |
| long test needed | seul le test long, dans des machines virtuelles avec une session GNOME, peut le vérifier |
| documented only | la conception l'énonce : une décision, une règle ou un non-objectif |
| proof in another repository | son test relève du dépôt des jeux ou du dépôt mobile |
| violated | le code ne le tenait pas |

Ce qui suit l'origine dit ce qui tient le requis : *a unit test pins it*
(un test unitaire le fixe), *an existing test covers it* (un test existant
le couvre), *its unit test shows the violation* (son test unitaire montre
l'écart).

Chaque requis porte un code stable `SD-<DOMAINE>-R<ligne>`, par exemple
`SD-DEFECTS-R02`. Les données se chargent **une fois** : elles sont
`noupdate`, un requis retouché à la main garde donc sa retouche à la mise à
jour du module. L'exception est un requis dont une nouvelle version récrit
le texte : la migration de cette version le recharge de son fichier, comme
une preuve dont la référence a changé, et son français revient du
catalogue.

## Le domaine Inventaire

Le domaine *Inventaire* (`sd_inv`, fichier `data/requirement_inventory.xml`)
porte les requis de l'inventaire Odoo des postes et de leurs decks : un par
décision, non-objectif et anti-objectif de sa conception, de code
`SD-INV-R<nn>`. Ses preuves sont des tests Odoo d'`erplibre_streamdeck`, des
tests Node de l'extension et des tests unitaires d'ERPLibre. Une décision que
le code ne tient pas encore reste à faire, étape *Développement*, et *Ce qui
manque* décrit l'écart. Un requis dont la garantie repose sur un autre le
liste sous *Dépend de*, et reste à faire, en le nommant dans *Ce qui
manque*, tant que celui-ci n'est pas fait.

Le test `tests/test_requirement_inventory.py` vérifie que chaque preuve
nomme un test qui existe : un test Odoo est importé et doit tourner sous
`--test-tags /<module>` ; dans un checkout d'ERPLibre, un test de l'extension,
du programme du deck ou d'ERPLibre doit figurer dans l'arbre commité de son
dépôt, l'extension clonée sous `script/gnome-extension/erplibre_home` et le
programme du deck sous `script/stream_deck/deck` (ce contrôle est sauté pour
un dépôt qui n'y est pas cloné). Un test Node déclaré dans une boucle
`for … of` sur un tableau littéral se nomme une fois par valeur de la
boucle ; un nom que la boucle ne produit pas n'est pas un test. Chaque test
des cinq fichiers de test de l'inventaire d'`erplibre_streamdeck` prouve
au moins un requis.

Le test `tests/test_requirement_proofs.py` soumet aux mêmes règles toutes
les preuves du module, de chaque domaine. Les jeux et l'application mobile
se lisent dans leurs clones, sous `script/stream_deck/games` et
`mobile/erplibre_home_mobile`. Une preuve de sorte *Test long* nomme la
commande ou un contrôle d'une étape des `ETAPES` de son fichier, le nom que
le test long donne à son verdict. Une preuve mobile nomme un test vitest
par les noms de ses `describe` et le sien joints par ` > `
(`erplibre_home_mobile:src/__tests__/<fichier>.test.ts::<describe> > <test>`),
ou une méthode `@Test` JUnit par `<Classe>::<méthode>` ; une variante
(`it.each`, `describe.skip`, …) ou un nom calculé ne nomme aucun test.

## Le domaine Surveillance

Le domaine *Surveillance* (`sd_mon`, fichier
`data/requirement_monitoring.xml`) porte les requis de la surveillance des
postes et de leurs decks : un par décision de l'utilisateur, choix de
conception, élément du côté Odoo, non-objectif et anti-objectif de sa
conception, de code `SD-MON-R<nn>`, à part de l'inventaire pour que chaque
partie du travail se vérifie seule. Ses preuves sont des tests Odoo
d'`erplibre_streamdeck`. Une décision de conception qu'aucun test Odoo ne
peut tenir, comme un poste verrouillé compté muet, est faite sans preuve,
MoSCoW *Devrait*, *Non fonctionnel*, sa raison dans *Réalisation*. Un écart
que le code a encore reste à faire et *Ce qui manque* le décrit. Un requis
dont la garantie repose sur un autre le liste sous *Dépend de*, et reste à
faire, en le nommant dans *Ce qui manque*, tant que celui-ci n'est pas fait.

Le test `tests/test_requirement_monitoring.py` vérifie que chaque preuve
nomme un test Odoo qui tourne sous `--test-tags /<module>`, que chaque test
des fichiers `test_streamdeck_monitor*.py` et `test_streamdeck_settings.py`
d'`erplibre_streamdeck` prouve au moins un requis, que les requis encore à
faire sont exactement ceux qu'il nomme, et qu'aucun n'est fait tant qu'un
requis dont il dépend ne l'est pas.

## Le domaine Pilotage

Le domaine *Pilotage* (`sd_ctl`, fichier `data/requirement_control.xml`)
porte les requis du pilotage du deck par Odoo, le troisième lot : un par
décision de l'utilisateur, choix de conception et anti-objectif de sa
conception, de code `SD-CTL-R<nn>`. `SD-CTL-R01` à `R49` couvrent les
réglages, la première partie du lot ; `SD-CTL-R50` à `R71` la disposition
des touches, la seconde, dont les tests prouvent aussi quatre
anti-objectifs de la première. Ses preuves sont des tests Odoo
d'`erplibre_streamdeck`, des tests Node de l'extension et des tests
unitaires d'ERPLibre, puisque la configuration traverse les trois dépôts.

Le test `tests/test_requirement_control.py` vérifie que chaque preuve nomme
un test qui existe, selon les mêmes règles que l'inventaire ; que chaque
test des fichiers `test_streamdeck_config*.py` et
`test_streamdeck_key_layout.py` d'`erplibre_streamdeck` prouve au moins un
requis ; que les tests qui tiennent les points de revue
du lot sont cités ; et que les requis encore à faire sont exactement ceux
qu'il nomme.

## Preuves et verdicts

Une ligne de preuve est un `devops.requirement.test` dont la référence nomme
un test d'un dépôt :

```text
<dépôt>:<chemin>::<identifiant du test>
```

| Sorte | Dépôt | Identifiant | Exemple |
|---|---|---|---|
| Test unitaire de dépôt | `erplibre`, `erplibre_streamdeck`, `erplibre-home-gnome-extension`, `streamdeck_game`, `erplibre_home_mobile` (JUnit, `.java`) | `Classe::méthode` | `erplibre_streamdeck:tests/test_deck_lock.py::LaCommandeSousVerrou::test_a_busy_deck_runs_nothing_and_exits_two` |
| Test Node | `erplibre-home-gnome-extension`, `erplibre_home_mobile` (vitest, `.test.ts`) | le nom du test ; pour vitest, les noms de ses `describe` et le sien joints par ` > ` | `erplibre-home-gnome-extension:test/unit/deck-service.test.js::restart goes through the unit only when it exists` |
| Test long | `erplibre` | le nom du contrôle | `erplibre:long_test/install_erplibre_home.py::extension-indicators` |
| Test Python | un module Odoo | son chemin pointé | `odoo.addons.erplibre_streamdeck.tests.test_streamdeck_access.TestStreamdeckAccess.test_the_manager_reads_the_whole_fleet` |

Un test Python est un test Odoo, nommé par le chemin pointé de sa méthode :
`script/test/odoo_test_report.py --modules erplibre_streamdeck` d'ERPLibre
lance les tests du module sur une base jetable et pousse leurs verdicts.

Un lanceur de tests pousse son verdict avec la seule référence, par
`record_result_by_reference` d'`erplibre_devops_requirement`, en tant
qu'utilisateur du groupe des lanceurs :

<!-- [common] -->

```python
models.execute_kw(
    db, uid, api_key,
    "devops.requirement.test", "record_result_by_reference",
    ["repo_unittest",
     "erplibre_streamdeck:tests/test_deck_lock.py::LaCommandeSousVerrou"
     "::test_a_busy_deck_runs_nothing_and_exits_two",
     "passed"],
    {"log": output, "duration": 0.8},
)
```

<!-- [en] -->

The verdict reaches every requirement whose proof carries that reference:
the example above updates two requirements in one call.

## Translation

The requirement names, descriptions and domain names are written in English
and ship in Canadian French: `i18n/fr_CA.po` holds the French of every one
of them, so loading the French language (`fr_CA`) shows the requirements in
French. *Achievement*, *What is missing* and *Notes* stay in English in
both languages: `erplibre_devops_requirement` does not declare these fields
translatable, so the module ships no French for them.

<!-- [fr] -->

Le verdict atteint tous les requis dont une preuve porte cette référence :
l'exemple ci-dessus met deux requis à jour en un appel.

## Traduction

Les noms et descriptions des requis et les noms des domaines sont écrits en
anglais et livrés en français canadien : `i18n/fr_CA.po` porte le français
de chacun d'eux, et charger la langue française (`fr_CA`) affiche donc les
requis en français. *Réalisation*, *Ce qui manque* et *Notes* restent en
anglais dans les deux langues : `erplibre_devops_requirement` ne déclare pas
ces champs traduisibles, le module n'en livre donc aucun français.

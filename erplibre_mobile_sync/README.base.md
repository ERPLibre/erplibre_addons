<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre Mobile Sync

Wakes the owners' phones through ntfy when a record of a model declared in
`sync_models.py` is created, changed or deleted. The message is empty: the
app answers it with its usual pull sync, so no record data travels through
ntfy. `readme/USAGE.md` shows how to declare a model in `SYNC_MODELS`.

## Sync traceability

The table `erplibre.mobile.sync.link` traces who synchronizes each record
from the app. It only traces: the sync never reads it, and without this
module the app syncs the same way and nothing is traced.

- A **row** is one note of the app linked to one Odoo record for one user:
  model, record ID, note ID, user, paired phone and app version last
  reported, first and last sync, last exchange.
- An **exchange** is one send, receive or delete, with its date, phone and
  app version. A row keeps its 20 newest exchanges; its first sync stays.
- The app calls `mobile_trace(entries, device_uuid, app_version)` and gets
  back the number of entries recorded. It records nothing for a user who is
  not internal, and skips an entry that is malformed, names an unknown
  model, or names a record missing or unreadable for the caller. A delete
  updates an existing row only. The phone is credited only when it is an
  active device of the caller; a date in the future counts as now.
- **Rights**: a user reads their own rows and exchanges, read only; an
  administrator reads and deletes every one. Nobody writes them by hand. A
  bridge may open the rows of its model to a group of managers, who then
  see only the rows of the records they can read: the search and the access
  check of the table test the record each row names, in SQL.
- **Settings › Users & Companies › Mobile sync links** (administrators):
  every row, each with its exchanges.
- The bridges `project_task_mobile_sync` and `crm_lead_mobile_sync` show a
  read-only **Mobile sync** tab on the task and the opportunity.

## In the ERPLibre Mobile application

The module adds a **Sync** menu to the ERPLibre Mobile application, for
every internal user, with the same rights as above: a user sees their own
rows, an administrator every row. On a database where this module is
already installed, update `erplibre_mobile_pairing` (it updates this module
too), not this module alone: the menu hangs under the application root of
`erplibre_mobile_pairing`, and Odoo does not update the dependencies of the
module it updates.

- **Sync › Links**: the rows, searchable by user, phone, model and note ID;
  filters "My links", last exchange (sent, received, deleted) and last
  sync date; grouped by user, phone, model, last exchange or day of the
  last sync.
- **Sync › Exchanges**: every exchange kept, read only, with its date,
  user, model, row, phone and app version; filters by kind of exchange and
  by date; grouped by exchange, phone or day.
- **Dashboard**: **Synced records** (the rows) and **Exchanges today**
  (since midnight in the user's timezone) are buttons that open what they
  count; **Last traced exchange** is the latest last sync of the rows.
  Each row keeps only its 20 newest exchanges, so a row exchanged more
  than 20 times in a day counts 20 that day.
- **Paired devices**: the form of a phone has two buttons, **Syncs** (the
  rows whose latest exchange came from that phone, latest sync first, each
  opening on its form with its exchanges) and **Exchanges** (the exchanges
  traced from that phone). Each counts only the rows the reader may see:
  on the phone of another user, an administrator counts every row.
- **Record** and **Open record**: the links, the exchanges and the
  exchanges of a link's form show a **Record** column naming the synced
  record, which opens it; the exchanges have an **Open record** button on
  each row, a link's form in its header. Both appear only for a reader of
  that record: the column stays empty and the button hidden when the
  record is deleted or the reader cannot read it, a private task
  reassigned to someone else for instance, even though the reader still
  sees their own row. The link list keeps **Record ID** as an optional
  column, hidden by default.

## Detailed traceability

- **Settings › ERPLibre Mobile › Sync traceability** (administrators only)
  holds three settings, stored as system parameters.
- **Detailed sync traceability**, off by default: each exchange may then
  keep which fields changed and how many paragraphs, never the text.
- **Purge old sync exchanges**, off by default, so an upgrade deletes no
  history: while it is off, the daily purge deletes nothing. Turned on, it
  shows **Keep (days)**, 90 by default, from 1 to 3650, and the daily
  purge deletes every exchange older than that, whatever the detail
  setting. The rows stay with their first and last sync. Either way, a
  row keeps only its 20 newest exchanges. A stored value that is not a
  whole number between 1 and 3650 counts as 90.
- The app calls `mobile_trace_settings()` and gets back `{"detail": bool}`,
  nothing else. `detail` is always `false` for a user who is not internal.
- **What a summary holds**: a `send` or `receive` entry may carry
  `changes = {"fields": [...], "added": n, "changed": n, "moved": n,
  "removed": n}`. `fields` names among `title`, `tags`, `date`, `done`,
  `archived` and `pinned`, each once; the four counts are paragraphs, whole
  numbers from 0 to 10000. Never the text itself.
- **When it is stored**: only while the detail setting is on, and only on
  a `send` or a `receive`, never on a `delete`. The **Changes** column of
  the exchanges spells it out, for example « Title, Tags; Paragraphs: 2
  added, 1 changed, 0 moved, 3 removed », or « No change ».
- An invalid summary (another key, an unknown or repeated field, a count
  that is not a whole number or out of bounds) is dropped: the exchange is
  still recorded, without it.

## Before and after of an exchange

- **See before/after**, on each row of the exchanges and of a link's
  form, opens a dialog with the exchange, its record, its changes summary
  and what the record looked like around the exchange. Nothing of it is
  stored: it is rebuilt on each opening from what Odoo already keeps of
  the record, whatever the detail setting.
- **Description**: rebuilt from Odoo's html history of the description
  (`html_field_history`, the revisions kept by
  `html.field.history.mixin`), side by side, **Before** and **After**.
  Tasks keep that history in Odoo; opportunities keep it through
  `crm_lead_mobile_sync`.
- **Tracked fields**: the changes of tracked fields (stage, title,
  assignees...) that Odoo logged in the record's chatter within the
  window, among the fields the reader may read.
- **Only what changed**: a description that reads the same before and
  after is left out, compared on what a reader sees (the paragraph Odoo
  hides, where the app writes its marker, and whitespace do not count),
  and so is a tracked field whose old and new values read the same. When
  nothing is left, the dialog shows the single line « No visible change
  in this window. ».
- **The window**: after is the record 5 minutes after the exchange. Before
  is the record 5 minutes before a send or a delete; for a receive, the
  record at the previous exchange of the same note, or 5 minutes before
  when there is none. The 5 minutes absorb the gap between the phone's
  clock, which dates the exchange, and the server's, which dates the
  revisions. The windows of one note never overlap: a send or a delete
  never starts before the point halfway between the previous exchange of
  the note and itself, and every window ends where the next one begins
  when that comes first. Each exchange shows its own changes as long as
  the two clocks differ by less than half the time between two exchanges
  of the note; beyond that, a change shows in the window of the next
  exchange. The dialog states the window it used.
- **History unavailable** replaces the description when the model keeps no
  html history (a contact, for instance), when the window starts before
  that history began (the history of a model starts when its
  `html_field_history` field is installed, read from the date of that
  field's external ID), when that start is unknown, or when the oldest
  revisions were dropped (Odoo keeps the 300 newest of a field) and the
  window starts before the oldest one kept.
- **Only for a reader of the record**: the button is hidden and the
  dialog refused when the record is deleted or the reader cannot read it,
  even on their own exchange.

<!-- [fr] -->

# ERPLibre Mobile Sync

Réveille par ntfy les téléphones des propriétaires quand un enregistrement
d'un modèle déclaré dans `sync_models.py` est créé, modifié ou supprimé. Le
message est vide : l'appli y répond par sa synchro habituelle, si bien
qu'aucune donnée ne passe par ntfy. `readme/USAGE.md` montre comment
déclarer un modèle dans `SYNC_MODELS`.

## Traçabilité de la synchro

La table `erplibre.mobile.sync.link` trace qui synchronise chaque fiche
depuis l'appli. Elle ne sert qu'à tracer : la synchro ne la lit jamais, et
sans ce module l'appli synchronise de la même façon et rien n'est tracé.

- Une **ligne** est une note de l'appli liée à un enregistrement Odoo pour
  un utilisateur : modèle, ID de l'enregistrement, identifiant de la note,
  utilisateur, derniers téléphone appairé et version de l'appli déclarés,
  première et dernière synchro, dernier échange.
- Un **échange** est un envoi, une réception ou une suppression, avec sa
  date, son téléphone et sa version de l'appli. Une ligne garde ses 20
  échanges les plus récents ; sa première synchro reste.
- L'appli appelle `mobile_trace(entries, device_uuid, app_version)`, qui
  rend le nombre d'entrées enregistrées. Rien n'est enregistré pour un
  utilisateur qui n'est pas interne, et une entrée est écartée quand elle
  est mal formée, nomme un modèle inconnu ou un enregistrement absent ou
  illisible pour l'appelant. Une suppression ne met à jour qu'une ligne
  existante. Le téléphone n'est crédité que s'il est un appareil actif de
  l'appelant ; une date dans le futur compte pour maintenant.
- **Droits** : un utilisateur lit ses propres lignes et leurs échanges, en
  lecture seule ; un administrateur les lit et les supprime toutes.
  Personne ne les écrit à la main. Un pont peut ouvrir les lignes de son
  modèle à un groupe de gestionnaires, qui ne voient alors que les lignes
  des enregistrements qu'ils peuvent lire : la recherche et le contrôle
  d'accès de la table testent l'enregistrement que nomme chaque ligne, en
  SQL.
- **Paramètres › Utilisateurs et sociétés › Liens de synchro mobile**
  (administrateurs) : toutes les lignes, chacune avec ses échanges.
- Les ponts `project_task_mobile_sync` et `crm_lead_mobile_sync` affichent
  un onglet **Synchro mobile** en lecture seule sur la tâche et
  l'opportunité.

## Dans l'application ERPLibre Mobile

Le module ajoute un menu **Synchros** à l'application ERPLibre Mobile, pour
tous les utilisateurs internes, avec les mêmes droits que plus haut : un
utilisateur voit ses propres lignes, un administrateur toutes les lignes.
Sur une base où ce module est déjà installé, mettre à jour
`erplibre_mobile_pairing` (qui met aussi ce module à jour), pas ce module
seul : le menu se range sous la racine de l'application
d'`erplibre_mobile_pairing`, et Odoo ne met pas à jour les dépendances du
module qu'il met à jour.

- **Synchros › Liens** : les lignes, à chercher par utilisateur,
  téléphone, modèle et identifiant de la note ; filtres « Mes liens »,
  dernier échange (envoi, réception, suppression) et date de la dernière
  synchro ; regroupées par utilisateur, téléphone, modèle, dernier échange
  ou jour de la dernière synchro.
- **Synchros › Échanges** : tous les échanges gardés, en lecture seule,
  avec leur date, utilisateur, modèle, ligne, téléphone et version de
  l'appli ; filtres par type d'échange et par date ; regroupés par échange,
  téléphone ou jour.
- **Tableau de bord** : **Fiches synchronisées** (les lignes) et
  **Échanges aujourd'hui** (depuis minuit dans le fuseau horaire de
  l'utilisateur) sont des boutons qui ouvrent ce qu'ils comptent ;
  **Dernier échange tracé** est la plus récente dernière synchro des
  lignes. Chaque ligne ne garde que ses 20 échanges les plus récents : une
  ligne échangée plus de 20 fois dans une journée en compte 20 ce jour-là.
- **Appareils jumelés** : la fiche d'un téléphone a deux boutons,
  **Synchros** (les lignes dont le dernier échange vient de ce téléphone,
  la plus récente synchro d'abord, chacune s'ouvrant sur sa fiche avec ses
  échanges) et **Échanges** (les échanges tracés depuis ce téléphone).
  Chacun ne compte que les lignes que le lecteur peut voir : sur le
  téléphone d'un autre utilisateur, un administrateur compte toutes les
  lignes.
- **Enregistrement** et **Ouvrir la fiche** : les liens, les échanges et
  les échanges de la fiche d'un lien montrent une colonne
  **Enregistrement** qui nomme la fiche synchronisée et l'ouvre ; les
  échanges ont un bouton **Ouvrir la fiche** sur chaque ligne, la fiche
  d'un lien dans son en-tête. Les deux n'apparaissent que pour un lecteur
  de cette fiche : la colonne reste vide et le bouton caché quand la fiche
  est supprimée ou que le lecteur ne peut pas la lire, une tâche privée
  réassignée à quelqu'un d'autre par exemple, même si le lecteur voit
  encore sa propre ligne. La liste des liens garde **ID de
  l'enregistrement** en colonne facultative, masquée par défaut.

## Traçabilité détaillée

- **Paramètres › ERPLibre Mobile › Traçabilité des synchros**
  (administrateurs seulement) porte trois réglages, gardés en paramètres
  système.
- **Traçabilité détaillée des synchros**, désactivée par défaut : chaque
  échange peut alors garder quels champs ont changé et combien de
  paragraphes, jamais le texte.
- **Purger les anciens échanges de synchro**, désactivé par défaut, si
  bien qu'une mise à jour n'efface aucun historique : tant qu'il est
  désactivé, la purge quotidienne ne supprime rien. Activé, il affiche
  **Conserver (jours)**, 90 par défaut, de 1 à 3650, et la purge
  quotidienne supprime tout échange plus ancien, quel que soit le réglage
  de détail. Les lignes restent avec leurs première et dernière synchros.
  Dans tous les cas, une ligne ne garde que ses 20 échanges les plus
  récents. Une valeur enregistrée qui n'est pas un entier entre 1 et 3650
  compte pour 90.
- L'appli appelle `mobile_trace_settings()`, qui rend `{"detail": bool}`
  et rien d'autre. `detail` vaut toujours `false` pour un utilisateur qui
  n'est pas interne.
- **Ce que porte un résumé** : une entrée `send` ou `receive` peut porter
  `changes = {"fields": [...], "added": n, "changed": n, "moved": n,
  "removed": n}`. `fields` nomme, une fois chacun, des champs parmi
  `title`, `tags`, `date`, `done`, `archived` et `pinned` ; les quatre
  nombres comptent des paragraphes, entiers de 0 à 10000. Jamais le texte
  lui-même.
- **Quand il est gardé** : seulement quand le réglage de détail est
  activé, et seulement sur un `send` ou un `receive`, jamais sur un
  `delete`. La colonne **Changements** des échanges l'écrit en clair, par
  exemple « Titre, Étiquettes; Paragraphes : 2 ajoutés, 1 modifiés,
  0 déplacés, 3 retirés », ou « Aucun changement ».
- Un résumé invalide (une autre clé, un champ inconnu ou répété, un
  nombre qui n'est pas entier ou hors bornes) est écarté : l'échange est
  enregistré quand même, sans lui.

## Avant et après d'un échange

- **Voir avant/après**, sur chaque ligne des échanges et de la fiche d'un
  lien, ouvre une boîte de dialogue avec l'échange, sa fiche, son résumé
  des changements et l'état de la fiche autour de l'échange. Rien n'en est
  gardé : tout est reconstruit à chaque ouverture à partir de ce qu'Odoo
  garde déjà de la fiche, quel que soit le réglage de détail.
- **Description** : reconstruite à partir de l'historique html de la
  description dans Odoo (`html_field_history`, les révisions que garde
  `html.field.history.mixin`), côte à côte, **Avant** et **Après**. Les
  tâches gardent cet historique dans Odoo ; les opportunités le gardent
  par `crm_lead_mobile_sync`.
- **Champs suivis** : les changements de champs suivis (étape, titre,
  assignés...) qu'Odoo a notés dans le fil de discussion de la fiche
  pendant la fenêtre, parmi les champs que le lecteur peut lire.
- **Seulement ce qui a changé** : une description identique avant et
  après est omise, comparée sur ce que voit le lecteur (le paragraphe
  qu'Odoo cache, où l'application écrit son marqueur, et les espaces ne
  comptent pas), de même qu'un champ suivi dont l'ancienne et la nouvelle
  valeur se lisent pareil. Quand il ne reste rien, la boîte de dialogue
  affiche la seule ligne « Aucun changement visible dans cette fenêtre. ».
- **La fenêtre** : après, c'est la fiche 5 minutes après l'échange. Avant,
  c'est la fiche 5 minutes avant un envoi ou une suppression ; pour une
  réception, la fiche au précédent échange de la même note, ou 5 minutes
  avant s'il n'y en a pas. Les 5 minutes absorbent l'écart entre l'horloge
  du téléphone, qui date l'échange, et celle du serveur, qui date les
  révisions. Les fenêtres d'une note ne se chevauchent jamais : un envoi
  ou une suppression ne commence jamais avant le point à mi-chemin entre
  le précédent échange de la note et lui, et chaque fenêtre s'arrête où
  commence la suivante si elle vient plus tôt. Chaque échange montre ses
  propres changements tant que les deux horloges diffèrent de moins de la
  moitié du temps entre deux échanges de la note ; au-delà, un changement
  apparaît dans la fenêtre de l'échange suivant. La boîte de dialogue
  indique la fenêtre retenue.
- **Historique indisponible** remplace la description quand le modèle ne
  garde pas d'historique html (un contact, par exemple), quand la fenêtre
  commence avant le début de cet historique (l'historique d'un modèle
  commence à l'installation de son champ `html_field_history`, lu dans la
  date de l'identifiant externe de ce champ), quand ce début est inconnu,
  ou quand les plus vieilles révisions ont été écartées (Odoo garde les
  300 plus récentes d'un champ) et que la fenêtre commence avant la plus
  ancienne gardée.
- **Seulement pour un lecteur de la fiche** : le bouton est caché et la
  boîte de dialogue refusée quand la fiche est supprimée ou que le lecteur
  ne peut pas la lire, même sur son propre échange.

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

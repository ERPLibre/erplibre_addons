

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
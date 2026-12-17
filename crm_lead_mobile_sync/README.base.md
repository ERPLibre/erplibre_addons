<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre Mobile Sync on Opportunities

Shows on the opportunity who synchronizes it from the ERPLibre mobile app,
from the table `erplibre.mobile.sync.link` of `erplibre_mobile_sync`.
Installed automatically with `erplibre_mobile_sync` and `crm`.

- **Mobile sync** tab on the opportunity form, read only and shown once the
  reader sees a row of the opportunity: user, phone, app version, first and
  last sync, last exchange. Rows are written by the app only, through
  `mobile_trace`.
- **Who sees which rows**: a user sees their own rows; a sales manager sees
  the rows of the opportunities they can read, never those of another
  company's opportunity; an administrator sees every row.
- **Html history of the Notes**: the opportunity's **Notes** keep Odoo's
  html history (`html.field.history.mixin`, as tasks do), so that **See
  before/after** of `erplibre_mobile_sync` can rebuild them around an
  exchange. The history starts with the update of this module: an
  exchange before it shows « History unavailable ». On a database where
  the module is already installed, update it (`-u crm_lead_mobile_sync`)
  to add the history column.
- **Tracked title, tags and closing date**: the opportunity's
  **Opportunity** (its title), **Tags** and **Expected Closing**, the
  fields a mobile note writes besides its notes, are logged in the chatter
  at each change, so that **See before/after** shows them. Odoo does not
  track them by default; only a changed value is logged, and changes made
  before the update of this module are not.

<!-- [fr] -->

# ERPLibre Mobile Sync sur les opportunités

Montre sur l'opportunité qui la synchronise depuis l'appli mobile ERPLibre,
à partir de la table `erplibre.mobile.sync.link` d'`erplibre_mobile_sync`.
Installé automatiquement avec `erplibre_mobile_sync` et `crm`.

- Onglet **Synchro mobile** du formulaire d'opportunité, en lecture seule et
  affiché dès que le lecteur voit une ligne de l'opportunité : utilisateur,
  téléphone, version de l'appli, première et dernière synchro, dernier
  échange. Seule l'appli écrit les lignes, par `mobile_trace`.
- **Qui voit quelles lignes** : un utilisateur voit ses propres lignes ; un
  gestionnaire des ventes voit les lignes des opportunités qu'il peut lire,
  jamais celles d'une opportunité d'une autre société ; un administrateur
  voit toutes les lignes.
- **Historique html des notes** : les **Notes** de l'opportunité gardent
  l'historique html d'Odoo (`html.field.history.mixin`, comme les tâches),
  pour que **Voir avant/après** d'`erplibre_mobile_sync` puisse les
  reconstruire autour d'un échange. L'historique commence avec la mise à
  jour de ce module : un échange antérieur affiche « Historique
  indisponible ». Sur une base où le module est déjà installé, le mettre à
  jour (`-u crm_lead_mobile_sync`) pour ajouter la colonne d'historique.
- **Titre, étiquettes et date de clôture suivis** : l'**Opportunité**
  (son titre), les **Étiquettes** et la **Date de clôture prévue**, les
  champs qu'une note mobile écrit en plus de ses notes, sont notés dans le
  fil de discussion à chaque changement, pour que **Voir avant/après** les
  montre. Odoo ne les suit pas par défaut ; seule une valeur changée est
  notée, et les changements antérieurs à la mise à jour de ce module ne le
  sont pas.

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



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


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
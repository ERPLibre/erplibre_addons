

# Menu de la passerelle dans ERPLibre Mobile

Place le menu **Passerelle mobile** d'`erplibre_mobile_gateway` dans
l'application ERPLibre Mobile d'`erplibre_mobile_pairing`. Installé
automatiquement avec `erplibre_mobile_pairing` et `erplibre_mobile_gateway`.

- Le menu principal de la passerelle devient un sous-menu de l'application,
  après le tableau de bord, les appareils jumelés, les synchros et les
  traces GPS. Seuls son parent et sa séquence changent : son nom, ses
  sous-menus et ses groupes restent ceux d'`erplibre_mobile_gateway`.
- **Qui le voit** : inchangé. Un utilisateur sans le groupe **Envoi** de la
  passerelle voit l'application, mais pas le menu de la passerelle.
- Mettre à jour `erplibre_mobile_gateway` seul remet le menu au premier
  niveau, puis Odoo met à jour ce module installé, qui le replace dans
  l'application.
- Désinstaller ce module remet le menu au premier niveau, à sa propre
  séquence.
<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre Mobile Gateway Menu

Puts the **Passerelle mobile** menu of `erplibre_mobile_gateway` in the
ERPLibre Mobile application of `erplibre_mobile_pairing`. Installed
automatically with `erplibre_mobile_pairing` and `erplibre_mobile_gateway`.
On a database where both are already installed, install it once
(`-i erplibre_mobile_gateway_menu` or Apps): Odoo installs an automatic
module only together with one of its dependencies, never on an update
(`-u`).

- The gateway's top-level menu becomes a submenu of the application, after
  the dashboard, the paired devices, the sync and the GPS tracks. Only its
  parent and its sequence change: its name, its submenus and its groups stay
  those of `erplibre_mobile_gateway`.
- **Who sees it**: unchanged. A user without the gateway's **Envoi** group
  sees the application but not the gateway menu.
- Updating `erplibre_mobile_gateway` alone puts the menu back on top, then
  Odoo updates this installed module, which moves it into the application
  again.
- Uninstalling this module puts the menu back on top, at its own sequence.

<!-- [fr] -->

# Menu de la passerelle dans ERPLibre Mobile

Place le menu **Passerelle mobile** d'`erplibre_mobile_gateway` dans
l'application ERPLibre Mobile d'`erplibre_mobile_pairing`. Installé
automatiquement avec `erplibre_mobile_pairing` et `erplibre_mobile_gateway`.
Sur une base où les deux sont déjà installés, l'installer une fois
(`-i erplibre_mobile_gateway_menu` ou Applications) : Odoo n'installe un
module automatique qu'en même temps que l'une de ses dépendances, jamais
lors d'une mise à jour (`-u`).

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

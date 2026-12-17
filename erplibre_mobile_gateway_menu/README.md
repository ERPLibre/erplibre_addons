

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



# ERPLibre Mobile Pairing

Pairs the ERPLibre mobile application with an Odoo user, one device record
and one expiring API key per phone; `readme/` describes the pairing, its
settings and its use. The module is also the **ERPLibre Mobile**
application of Odoo: an entry of the main menu, with the phone app's icon,
that groups what the server knows of the phones.

## Menus

- **Dashboard**, the page the application opens on.
- **Paired devices**: the devices the user can read, filtered on the
  active ones; the same list as Settings › Users & Companies › Mobile devices, which
  stays as an administrator's shortcut.
- **Configuration › Settings**, administrators only: the ERPLibre Mobile
  block of the general settings.

The modules that extend the application add their own submenus between
Paired devices and Configuration.

## Dashboard

One record that every user opens; its figures are computed at each display,
with the reader's rights.

- **Active phones**, **Pending pairings**, **Revoked in the last 7 days**:
  devices by state, the last one by revocation date. Each figure is a
  button that opens the devices it counts.
- **Last sync**: the latest `last_activity` of the devices, which the phone
  sets at each synchronization.
- **Last sync per user**: for each user, the active phone that synchronized
  last, with its app version.
- **Pairing refusals (24 h)**, administrators only: failed requests on the
  pairing routes over the last 24 hours, as counted by their rate limit.

The server records no synchronization error: no figure shows one.

## Access rights

Every internal user (`base.group_user`) opens the application and reads
their own devices; an administrator (`base.group_system`) reads every
device, the pairing refusals and the Configuration menu. Portal and public
users do not see the application.

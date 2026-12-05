Pairs the ERPLibre mobile application with an Odoo user. Each phone gets its
own device record and its own expiring API key, so one phone is revoked
without touching the others.

Two ways to pair: a QR code that a user (or an administrator, for another
user) shows from Odoo and the app scans, or a login with the user's password
and, when the user has one, the two-factor code. A pairing code is single
use and short lived.

Every RPC of the app other than the chat carries the device key. The app
renews the key silently before it expires; after the re-confirmation period
it asks the user to sign in again. Revoking a device deletes its key and
refuses every renewal; Odoo's own deletion of a device key counts as a
revocation, and so does archiving its user or moving them out of the
internal users. The chat keeps the web session.

The module also holds the ntfy helper that tells the phones of a user that
their data changed, with one topic per device; `erplibre_mobile_sync` uses
it for the models it declares. The ping is a model method of `/jsonrpc`,
so it needs no database binding.

*Settings › General Settings › ERPLibre Mobile*:

| Setting | Default |
|---|---|
| Key lifetime (days), 7 to 365 | 30 |
| Re-confirmation period (days), 1 to 3650 | 90 |
| Automatic sync | on |
| Poll interval (1, 5, 15 or 30 minutes) | 5 |
| ntfy server URL (empty disables the signal) | empty |
| ntfy publish token | empty |
| ntfy subscribe token | empty |
| ntfy topic prefix (up to 32 letters, digits, `-` or `_`) | `erplibre-` |
| Offer a password reset on revocation | off |
| Block revoked hardware | off |

The mobile app renews its key once less than 5 days remain: that rule is the
app's, the server does not enforce it. The lifetime starts at 7 days so that a
key is not renewed at every sync, since each renewal clears the registry cache
of every Odoo worker. A user's key also ends at the longest *API Keys maximum
duration* among the user's groups, as a key the user creates would; a group
duration under 7 days makes the app renew the key at every sync, and groups
whose durations are all 0 bound it to 1 day, as Odoo bounds a key the user
creates. Administrators are not bounded by the groups.

## Synchronization

*Automatic sync* and *Poll interval* are the defaults of the phones. A phone
receives them when it pairs, then in the answer to the ping that ends each
full sync: a phone that follows Odoo applies a change at its next sync, and
a phone whose user changed the setting on it keeps its own. An unticked
box is stored as such. Before version 18.0.1.3.0 an unticked box stored
nothing, so a database updated from an older version reads it as on: untick
it again to keep the phones on manual sync.

## ntfy

The server posts the change signal with the publish token, which needs write
access to the topics `<prefix>*`. Each phone receives the subscribe token when
it pairs: give it read access only to `<prefix>*`. Without a subscribe token,
the phones get none and receive no signal from a server that requires one;
they still sync on their poll interval. A revoked device keeps reading the
topics it knows until the subscribe token changes, and its own topic is no
longer signalled; a new subscribe token reaches a phone when it pairs again.
At most 10 devices of a user are signalled, the most recently active ones,
and the posts of one change stop after 10 seconds. A post the server refuses,
for a missing or read-only publish token, is logged with its HTTP status.

## Limits

Failed pairing attempts are counted over 15 minutes: 10 per client address,
and 5 per login from one address, so the failures sent from one address do
not lock a user out of their own. Once a login gathers 50 failures from all
addresses, an address that already failed on it is refused, while an address
without failure still tries; once it gathers 200, every address is refused
until failures leave the window. That stops the login pairing and the
password renewal of its user for that time, never a renewal by key, which
counts a wrong key against the address only. Wrong 2FA codes are limited to
5 per user, whichever route or device sent them, and a 2FA code pairs once.
The email 2FA bridge sends at most 5 codes per user. A request that meets a
concurrent request on the same counter waits for it up to 1 second, then is
refused with a wait of 1 second; a request its counts already refuse is
refused at once.

Behind a reverse proxy, run Odoo with `proxy_mode` and keep its own port out
of reach: the client address is then the one the proxy forwards, and anyone
who reaches the port directly could forge it. Odoo trusts the forwarded
address only when the request also carries `X-Forwarded-Host`. A request rate
limit on `/erplibre_mobile/pair/` in the proxy (nginx `limit_req`) adds a
bound that holds before Odoo.

## Revocation

*Block revoked hardware* refuses to pair again, by login or QR code, a phone
whose device an administrator revoked; a device the owner revoked blocks
nothing. The phone identifier comes from the app: this guards against pairing
a lost phone again by mistake, it does not stop a modified app.

The revoke dialog shows the address that would receive the password reset
mail, and sends it only when the owner's address is the one they had when the
device was paired: an address changed since, possibly by a holder of the
device key, gets a warning instead. No renewal records the address again,
since the app renews by password on its own once its key was replaced. A
device already revoked cannot be revoked again, so an administrator's block
stays.

Archiving a user, or moving them out of the internal users, revokes their
devices; a user made active and internal again pairs their phones again.

*My profile › Account Security › Pair a phone* shows the QR code that the
app scans; an administrator does the same for another user from the user's
form. *Settings › Users & Companies › Mobile devices* lists the devices, their
expiry and activity, and revokes them.

The app talks to four routes, all answering JSON with `Cache-Control:
no-store`. A POST body is JSON sent as `Content-Type: application/json`; any
other type is refused with `bad_request` on the field `content_type`.

- `GET /erplibre_mobile/pair/info`: module, API version, pairing settings;
  the database name only when the `db` parameter names it.
- `POST /erplibre_mobile/pair/claim`: trades a pairing code for a device key.
- `POST /erplibre_mobile/pair/login`: trades a login and password (and 2FA
  code) for a device key.
- `POST /erplibre_mobile/pair/renew`: trades the current key, or the
  password, for a new key. Without the right key, every refusal is
  `key_invalid`; the password mode tells a revoked or unknown device.

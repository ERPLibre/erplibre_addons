Lets users under Odoo's email two-factor authentication pair a phone by
login: the app asks Odoo to email them the code. Only the code of that mail
pairs, once, within 15 minutes; asking for it records a login, as Odoo's web
login does, so every earlier code stops working. A user receives at most 5
such mails per 15 minutes, from all addresses. Off by default, switched on
in *Settings › General Settings › ERPLibre Mobile*. Installs itself when
`erplibre_mobile_pairing` and `auth_totp_mail_enforce` are both present.

# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

# Error code of the pairing routes -> (HTTP status, counted by the rate limit).
ERRORS = {
    "bad_request": (400, False),
    "database_mismatch": (409, False),
    "code_invalid": (401, True),
    "credentials_invalid": (401, True),
    "totp_required": (401, False),
    "totp_invalid": (401, True),
    "mfa_unsupported": (403, False),
    "user_not_allowed": (403, False),
    # Answered only to a caller who passed every credential check.
    "hardware_blocked": (403, False),
    "device_unknown": (404, True),
    "device_revoked": (403, True),
    "key_invalid": (401, True),
    "reconfirm_required": (403, False),
    "rate_limited": (429, False),
    "mail_unavailable": (409, False),
}

# The ``message`` of each error body: English, for the app's logs only. One
# text per code, so two causes of one code read the same to the client.
MESSAGES = {
    "bad_request": "A field is missing or malformed.",
    "database_mismatch": "The request did not reach this database.",
    "code_invalid": "The pairing code is unknown, used or expired.",
    "credentials_invalid": "Wrong login or password.",
    "totp_required": "A two-factor authentication code is required.",
    "totp_invalid": "The two-factor authentication code is wrong or stale.",
    "mfa_unsupported": "This two-factor authentication method cannot pair here.",
    "user_not_allowed": "Only an internal user can pair a mobile device.",
    "hardware_blocked": "This phone belongs to a revoked device.",
    "device_unknown": "No device has this UUID.",
    "device_revoked": "The device is revoked; pair the phone again.",
    "key_invalid": "The key is not the current key of this device.",
    "reconfirm_required": "The re-confirmation period is over.",
    "rate_limited": "Too many failures; retry later.",
    "mail_unavailable": "The code could not be sent by email.",
}


class PairingError(Exception):
    """A refusal of a pairing route, answered with its contract error body.

    ``code`` is a key of ``ERRORS``; ``extra`` holds the fields the contract
    adds to the body for that code (``field``, ``retry_after``, ...).
    """

    def __init__(self, code, **extra):
        super().__init__(code)
        self.code = code
        self.extra = extra

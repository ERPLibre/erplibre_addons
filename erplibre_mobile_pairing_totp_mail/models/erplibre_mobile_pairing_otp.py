# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from datetime import timedelta

from odoo import api, fields, models

from odoo.addons.erplibre_mobile_pairing.exceptions import PairingError

# How long after ``pair/mail_code`` sends it the code may pair.
MAIL_CODE_VALIDITY = timedelta(minutes=15)


class ErplibreMobilePairingOtp(models.Model):
    """The email 2FA code ``pair/mail_code`` sent, armed for one pairing.

    An email 2FA code derives from the user's last login: any code of the
    current key, a web login's included, passes Odoo's check. The row of the
    user also holds the digest of the key that ``pair/mail_code`` sent a code
    of, and its deadline: only that code pairs, once.
    """

    _inherit = "erplibre.mobile.pairing.otp"

    mail_key_hash = fields.Char()
    mail_deadline = fields.Datetime()

    @api.model
    def _arm_mail(self, user, key):
        """Let one code of the email 2FA ``key`` of ``user`` pair, for a while."""
        self._execute_guarded(
            """
            INSERT INTO erplibre_mobile_pairing_otp
                (user_id, mail_key_hash, mail_deadline)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE
                SET mail_key_hash = EXCLUDED.mail_key_hash,
                    mail_deadline = EXCLUDED.mail_deadline
            RETURNING id
            """,
            [
                user.id,
                self._key_hash(key),
                fields.Datetime.now() + MAIL_CODE_VALIDITY,
            ],
        )

    @api.model
    def _disarm_mail(self, user, key):
        """Spend the armed code of ``user``; ``totp_invalid`` unless armed.

        The code must belong to the armed ``key``, before its deadline. One
        statement checks and clears the row, so a code pairs once.
        """
        rows = self._execute_guarded(
            """
            UPDATE erplibre_mobile_pairing_otp
            SET mail_key_hash = NULL, mail_deadline = NULL
            WHERE user_id = %s AND mail_key_hash = %s AND mail_deadline >= %s
            RETURNING id
            """,
            [user.id, self._key_hash(key), fields.Datetime.now()],
        )
        if not rows:
            raise PairingError("totp_invalid")

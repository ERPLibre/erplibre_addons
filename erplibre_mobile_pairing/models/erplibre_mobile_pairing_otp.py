# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from psycopg2.errors import SerializationFailure

from odoo import api, fields, models
from odoo.tools.misc import hmac

from ..const import LOCK_BUSY_RETRY_SECONDS
from ..exceptions import PairingError


class ErplibreMobilePairingOtp(models.Model):
    """The last 2FA code of each user spent by a pairing route.

    One row per user: the keyed digest of the 2FA key the code belongs to,
    and the time step the code matched. A code of the same key at that step
    or an earlier one is refused, so a code seen once pairs nothing more.

    No access right is granted: only the 2FA check writes and reads it, in
    SQL.
    """

    _name = "erplibre.mobile.pairing.otp"
    _description = "ERPLibre mobile pairing spent 2FA code"
    _log_access = False

    user_id = fields.Many2one("res.users", required=True, ondelete="cascade")
    key_hash = fields.Char()
    counter = fields.Integer()

    _sql_constraints = [
        ("user_unique", "unique(user_id)", "A user has one spent 2FA code."),
    ]

    @api.model
    def _key_hash(self, key):
        """Return the digest of the 2FA ``key`` (bytes), keyed by the database."""
        return hmac(self.env(su=True), "erplibre_mobile_pairing-otp", key.hex())

    @api.model
    def _execute_guarded(self, query, params):
        """Run ``query`` in a savepoint and return its rows.

        A row rewritten by a transaction that committed after the snapshot
        of this one raises a serialization error; it is answered as
        ``rate_limited``, at once, instead of an error that Odoo would replay
        after a sleep.
        """
        cr = self.env.cr
        try:
            with cr.savepoint(flush=False):
                cr.execute(query, params, log_exceptions=False)
                rows = cr.fetchall()
        except SerializationFailure as err:
            raise PairingError(
                "rate_limited", retry_after=LOCK_BUSY_RETRY_SECONDS
            ) from err
        self.invalidate_model()
        return rows

    @api.model
    def _spend(self, user, key, counter):
        """Spend the 2FA code of ``user`` matched at step ``counter`` of ``key``.

        Raise ``totp_invalid`` when a code of the same key at this step or a
        later one was already spent. One statement inserts or advances the
        row, so two uses of one code cannot both pass.
        """
        rows = self._execute_guarded(
            """
            INSERT INTO erplibre_mobile_pairing_otp (user_id, key_hash, counter)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE
                SET key_hash = EXCLUDED.key_hash, counter = EXCLUDED.counter
                WHERE erplibre_mobile_pairing_otp.key_hash
                        IS DISTINCT FROM EXCLUDED.key_hash
                    OR erplibre_mobile_pairing_otp.counter < EXCLUDED.counter
            RETURNING id
            """,
            [user.id, self._key_hash(key), counter],
        )
        if not rows:
            raise PairingError("totp_invalid")

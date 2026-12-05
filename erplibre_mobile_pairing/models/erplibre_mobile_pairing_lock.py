# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import hashlib
from datetime import timedelta
from time import monotonic

from psycopg2.errors import DeadlockDetected, LockNotAvailable, SerializationFailure

from odoo import api, fields, models


def lock_id(key):
    """Return the advisory lock id of the rate-limit ``key``.

    A signed 64-bit integer drawn from the SHA-256 of the key, prefixed with
    the module name so that it stays apart from the other users of advisory
    locks.
    """
    digest = hashlib.sha256(f"erplibre_mobile_pairing:{key}".encode()).digest()
    return int.from_bytes(digest[:8], "big", signed=True)


class ErplibreMobilePairingLock(models.Model):
    """One row per rate-limit key, rewritten by every failure on that key.

    Odoo runs a request in REPEATABLE READ: its snapshot is fixed at its
    first statement, so it is blind to the failures that a concurrent request
    commits later. Two locks close that gap:

    - an advisory lock per key, held until the transaction ends: while a
      request holds a key, a second request on that key waits for it, a
      bounded time, then is refused;
    - the row of the key, locked with ``FOR UPDATE NOWAIT``: a row rewritten
      by a transaction that committed after this one's snapshot raises a
      serialization error, caught in a savepoint, and refuses the request.

    A refused request gets ``rate_limited`` with a short wait, never an error
    that Odoo would replay after a sleep while it holds a worker. The row of
    a key appears with its first failure: a request whose snapshot predates
    that first commit misses that one failure.

    No access right is granted: only the rate limit writes it, in SQL.
    """

    _name = "erplibre.mobile.pairing.lock"
    _description = "ERPLibre mobile pairing rate-limit lock"
    _log_access = False

    key = fields.Char(required=True)
    touched = fields.Datetime(required=True)

    _sql_constraints = [
        ("key_unique", "unique(key)", "A rate-limit key exists once."),
    ]

    @api.model
    def _acquire(self, keys, timeout=0):
        """Lock each of ``keys`` until the transaction ends.

        A key held by another transaction is waited for, ``timeout`` seconds
        at most for all the keys; 0 waits not at all. Return False when a key
        is still held after that, or when the row of one was rewritten after
        the snapshot of this transaction; return True otherwise, and for no
        key. A transaction that already holds a key takes it again.
        """
        cr = self.env.cr
        deadline = monotonic() + timeout
        for key in keys:
            if not self._lock_key(key, deadline - monotonic()):
                return False
        if not keys:
            return True
        try:
            with cr.savepoint(flush=False):
                cr.execute(
                    """
                    SELECT key FROM erplibre_mobile_pairing_lock
                    WHERE key = ANY(%s) FOR UPDATE NOWAIT
                    """,
                    [list(keys)],
                    log_exceptions=False,
                )
        except (LockNotAvailable, SerializationFailure):
            return False
        return True

    @api.model
    def _lock_key(self, key, timeout):
        """Take the advisory lock of ``key``, waiting ``timeout`` seconds at most.

        Return whether the lock is held. The wait is PostgreSQL's
        ``lock_timeout``, set for the one statement inside a savepoint; a
        deadlock with another waiter ends the wait as a timeout does.
        """
        cr = self.env.cr
        cr.execute("SELECT pg_try_advisory_xact_lock(%s)", [lock_id(key)])
        if cr.fetchone()[0]:
            return True
        if timeout <= 0:
            return False
        try:
            with cr.savepoint(flush=False):
                cr.execute("SELECT current_setting('lock_timeout')")
                previous = cr.fetchone()[0]
                cr.execute(
                    "SELECT set_config('lock_timeout', %s, true)",
                    [f"{max(round(timeout * 1000), 1)}ms"],
                )
                cr.execute(
                    "SELECT pg_advisory_xact_lock(%s)",
                    [lock_id(key)],
                    log_exceptions=False,
                )
                cr.execute("SELECT set_config('lock_timeout', %s, true)", [previous])
        except (LockNotAvailable, DeadlockDetected):
            return False
        return True

    @api.model
    def _touch(self, keys):
        """Write the row of each of ``keys``, creating it when absent.

        The caller holds the keys (``_acquire``). A row that a concurrent
        transaction created after the snapshot of this one raises a
        serialization error, ignored: the row exists, and its writer's
        commit already marks the key as rewritten.
        """
        now = fields.Datetime.now()
        for key in keys:
            try:
                with self.env.cr.savepoint(flush=False):
                    self.env.cr.execute(
                        """
                        INSERT INTO erplibre_mobile_pairing_lock (key, touched)
                        VALUES (%s, %s)
                        ON CONFLICT (key) DO UPDATE SET touched = EXCLUDED.touched
                        """,
                        [key, now],
                        log_exceptions=False,
                    )
            except SerializationFailure:
                continue

    @api.autovacuum
    def _gc_locks(self):
        """Delete the rows untouched for a day, far outside the window."""
        self.env.cr.execute(
            "DELETE FROM erplibre_mobile_pairing_lock WHERE touched < %s",
            [fields.Datetime.now() - timedelta(days=1)],
        )

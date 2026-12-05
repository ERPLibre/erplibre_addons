# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import threading
import time
from contextlib import closing

from odoo import SUPERUSER_ID, api, sql_db
from odoo.tests import BaseCase, tagged

from ..const import (
    LOCK_WAIT_SECONDS,
    RATE_MAX_PER_IP,
    RATE_SUBJECT_CEILING,
    RATE_SUBJECT_SPREAD,
)
from ..models.erplibre_mobile_pairing_lock import lock_id
from ..tools import hash_secret, rate_ip
from .common import PairingCommon

# Invented values: addresses of the documentation ranges, a made-up subject.
IP = "192.0.2.10"
OTHER_IP = "198.51.100.7"
SUBJECT = hash_secret("rate-lock-example")


@tagged("post_install", "-at_install")
class TestRateTools(BaseCase):
    def test_rate_ip_groups_ipv6_by_64(self):
        self.assertEqual(rate_ip("2001:db8::1"), rate_ip("2001:db8::ffff"))
        self.assertEqual(rate_ip("2001:db8::1"), "2001:db8::/64")
        self.assertNotEqual(rate_ip("2001:db8::1"), rate_ip("2001:db8:0:1::1"))

    def test_rate_ip_maps_ipv4(self):
        self.assertEqual(rate_ip("::ffff:192.0.2.10"), IP)
        self.assertEqual(rate_ip(IP), IP)

    def test_rate_ip_keeps_unparsed(self):
        self.assertIsNone(rate_ip(None))
        self.assertEqual(rate_ip("unix-socket"), "unix-socket")


@tagged("post_install", "-at_install")
class TestRateLock(PairingCommon):
    def _lock_keys(self):
        self.env.cr.execute(
            "SELECT key FROM erplibre_mobile_pairing_lock WHERE key IN %s",
            [(f"ip:{IP}", f"pair:{SUBJECT}:{IP}", f"subject:{SUBJECT}")],
        )
        return {row[0] for row in self.env.cr.fetchall()}

    def _fail(self, ip, subject, count=1):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        for __ in range(count):
            Attempt._record_failure(ip, subject, "login")

    def test_lock_row_written_on_failure_only(self):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        self.assertEqual(Attempt._retry_after(IP, SUBJECT), 0)
        self.assertEqual(self._lock_keys(), set())
        Attempt._record_failure(IP, SUBJECT, "login")
        self.assertEqual(self._lock_keys(), {f"ip:{IP}", f"pair:{SUBJECT}:{IP}"})

    def test_pair_limit_per_address(self):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        self._fail(IP, SUBJECT, 5)
        self.assertGreater(Attempt._retry_after(IP, SUBJECT), 0)
        # The failures of one address never refuse the subject elsewhere.
        self.assertEqual(Attempt._retry_after(OTHER_IP, SUBJECT), 0)

    def test_spread_failures_refuse_failed_address_only(self):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        for index in range(RATE_SUBJECT_SPREAD):
            self._fail(f"198.51.100.{index + 1}", SUBJECT)
        # Past the spread, an address that already failed on the subject is
        # refused; an address without failure still passes.
        self.assertGreater(Attempt._retry_after("198.51.100.1", SUBJECT), 0)
        self.assertEqual(Attempt._retry_after(IP, SUBJECT), 0)

    def test_subject_without_address(self):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        self._fail(False, SUBJECT, 5)
        self.assertGreater(Attempt._retry_after(False, SUBJECT), 0)
        self.assertEqual(self._lock_keys(), {f"subject:{SUBJECT}"})

    def test_spread_ceiling_refuses_every_address(self):
        Attempt = self.env["erplibre.mobile.pairing.attempt"]
        for index in range(RATE_SUBJECT_CEILING):
            self._fail(f"2001:db8:{index:x}::/64", SUBJECT)
        # Past the ceiling, an address without failure is refused too.
        self.assertGreater(Attempt._retry_after(IP, SUBJECT), 0)
        self.assertEqual(Attempt._retry_after(IP, False), 0)

    def _hold(self, key):
        """Hold the advisory lock of ``key`` in a real transaction of its own.

        Return its cursor, as a concurrent request would hold the key until
        its commit; the caller closes it.
        """
        db = sql_db.db_connect(self.env.cr.dbname)
        cr_other = db.cursor()
        cr_other.execute("SELECT pg_advisory_xact_lock(%s)", [lock_id(key)])
        return cr_other

    def test_contended_key_waits_then_refused(self):
        with closing(self._hold(f"ip:{IP}")) as cr_other:
            # Waiting without bound would fail here, not hang.
            self.env.cr.execute("SET LOCAL lock_timeout = '5s'")
            start = time.monotonic()
            wait = self.env["erplibre.mobile.pairing.attempt"]._retry_after(IP, SUBJECT)
            elapsed = time.monotonic() - start
            self.assertEqual(wait, 1)
            self.assertGreaterEqual(elapsed, LOCK_WAIT_SECONDS * 0.9)
            self.assertLess(elapsed, LOCK_WAIT_SECONDS + 1)
            # The wait leaves the transaction's own lock_timeout as it was.
            self.env.cr.execute("SHOW lock_timeout")
            self.assertEqual(self.env.cr.fetchone()[0], "5s")
            cr_other.rollback()

    def test_contended_key_taken_once_released(self):
        # The concurrent request ends during the wait: this one goes on.
        with closing(self._hold(f"ip:{IP}")) as cr_other:
            release = threading.Timer(0.2, cr_other.rollback)
            release.start()
            self.addCleanup(release.join)
            start = time.monotonic()
            wait = self.env["erplibre.mobile.pairing.attempt"]._retry_after(IP, SUBJECT)
            self.assertEqual(wait, 0)
            self.assertLess(time.monotonic() - start, LOCK_WAIT_SECONDS)
            release.join()

    def test_contended_key_over_limit_refused_at_once(self):
        # A request that its counts already refuse does not wait for a key.
        self._fail(IP, False, RATE_MAX_PER_IP)
        with closing(self._hold(f"ip:{IP}")) as cr_other:
            start = time.monotonic()
            wait = self.env["erplibre.mobile.pairing.attempt"]._retry_after(IP, SUBJECT)
            self.assertGreater(wait, 1)
            self.assertLess(time.monotonic() - start, LOCK_WAIT_SECONDS / 2)
            cr_other.rollback()

    def test_stale_snapshot_refused_at_once(self):
        # Two real transactions of their own, outside the test transaction:
        # what one commits is visible to the other only through a new
        # snapshot, as between two HTTP requests.
        db = sql_db.db_connect(self.env.cr.dbname)
        self.addCleanup(self._purge, db)
        with closing(db.cursor()) as cr_first, closing(db.cursor()) as cr_second:
            first = api.Environment(cr_first, SUPERUSER_ID, {})
            second = api.Environment(cr_second, SUPERUSER_ID, {})
            Attempt = first["erplibre.mobile.pairing.attempt"]
            # The lock row exists before the second request starts.
            Attempt._record_failure(False, SUBJECT, "login")
            first.flush_all()
            cr_first.commit()
            # The second request fixes its snapshot before the next failures.
            cr_second.execute("SELECT 1")
            for __ in range(4):
                self.assertEqual(Attempt._retry_after(False, SUBJECT), 0)
                Attempt._record_failure(False, SUBJECT, "login")
            first.flush_all()
            cr_first.commit()
            # Its snapshot counts one failure: the rewritten lock row refuses
            # it at once, without an error that Odoo would replay.
            Stale = second["erplibre.mobile.pairing.attempt"]
            self.assertEqual(Stale._retry_after(False, SUBJECT), 1)
            cr_second.rollback()
            second.invalidate_all()
            self.assertGreater(Stale._retry_after(False, SUBJECT), 1)

    def _purge(self, db):
        """Delete what the real transactions of the test committed."""
        with closing(db.cursor()) as cr:
            cr.execute(
                "DELETE FROM erplibre_mobile_pairing_attempt WHERE subject = %s",
                [SUBJECT],
            )
            cr.execute(
                "DELETE FROM erplibre_mobile_pairing_lock WHERE key = %s",
                [f"subject:{SUBJECT}"],
            )
            cr.commit()

    def test_gc_locks(self):
        self.env["erplibre.mobile.pairing.attempt"]._record_failure(IP, False, "claim")
        self.env.cr.execute(
            "UPDATE erplibre_mobile_pairing_lock SET touched = touched - "
            "interval '2 days' WHERE key = %s",
            [f"ip:{IP}"],
        )
        self.env["erplibre.mobile.pairing.lock"]._gc_locks()
        self.assertFalse(self._lock_keys())

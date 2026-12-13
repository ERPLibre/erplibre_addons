# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import math
from datetime import timedelta

from odoo import api, fields, models

from ..const import (
    LOCK_BUSY_RETRY_SECONDS,
    LOCK_WAIT_SECONDS,
    RATE_MAX_PER_IP,
    RATE_MAX_PER_SUBJECT,
    RATE_SUBJECT_CEILING,
    RATE_SUBJECT_SPREAD,
    RATE_WINDOW_SECONDS,
)


class ErplibreMobilePairingAttempt(models.Model):
    """One counted failure of a pairing route, read by the rate limit.

    No access right is granted: only the routes write and read it, in sudo.
    """

    _name = "erplibre.mobile.pairing.attempt"
    _description = "ERPLibre mobile pairing failure"
    _order = "create_date desc, id desc"

    ip = fields.Char(string="IP Address", index=True)
    # Hashed subject (a login, a user, ...), never the clear value.
    subject = fields.Char(index=True)
    route = fields.Char()

    @api.model
    def _lock_keys(self, ip, subject):
        """Return the rate-limit lock keys of a request on ``ip``, ``subject``.

        With an address, the address and the (subject, address) pair: two
        requests from two addresses never share a key. Without one, the
        subject alone.
        """
        if ip:
            return [f"ip:{ip}"] + ([f"pair:{subject}:{ip}"] if subject else [])
        return [f"subject:{subject}"] if subject else []

    @api.model
    def _retry_after(self, ip, subject=False):
        """Return 0 when ``ip`` and ``subject`` may try again, else the wait.

        The keys of the request are locked first, until the transaction ends
        (``erplibre.mobile.pairing.lock``), then the failures are counted
        (``_count_wait``). A key held by a concurrent request is waited for
        up to ``LOCK_WAIT_SECONDS``, unless the counts this transaction sees
        already refuse the request, which is answered at once. A key still
        held after the wait, or rewritten since the snapshot of this
        transaction, returns ``LOCK_BUSY_RETRY_SECONDS``.
        """
        Lock = self.env["erplibre.mobile.pairing.lock"]
        keys = self._lock_keys(ip, subject)
        if not Lock._acquire(keys):
            wait = self._count_wait(ip, subject)
            if wait:
                return wait
            if not Lock._acquire(keys, timeout=LOCK_WAIT_SECONDS):
                return LOCK_BUSY_RETRY_SECONDS
        return self._count_wait(ip, subject)

    @api.model
    def _count_wait(self, ip, subject):
        """Return 0 when the counted failures allow a try, else the wait.

        ``ip`` counts every failure of the address, up to ``RATE_MAX_PER_IP``.
        With an address, ``subject`` counts the failures of the pair, up to
        ``RATE_MAX_PER_SUBJECT``, or up to 1 once the subject gathers
        ``RATE_SUBJECT_SPREAD`` failures from all addresses; and every
        failure of the subject, up to ``RATE_SUBJECT_CEILING``. Without an
        address, ``subject`` counts all its failures, up to
        ``RATE_MAX_PER_SUBJECT``.

        The wait is in seconds, rounded up, from 1 to the window: the time
        until enough counted failures leave the sliding window to bring the
        busiest count back under its limit.
        """
        now = fields.Datetime.now()
        window = timedelta(seconds=RATE_WINDOW_SECONDS)
        recent = [("create_date", ">", now - window)]
        counts = []
        if ip:
            counts.append(([("ip", "=", ip)], RATE_MAX_PER_IP))
            if subject:
                spread = self.sudo().search_count(
                    [("subject", "=", subject), *recent], limit=RATE_SUBJECT_SPREAD
                )
                limit = 1 if spread >= RATE_SUBJECT_SPREAD else RATE_MAX_PER_SUBJECT
                counts.append(([("subject", "=", subject), ("ip", "=", ip)], limit))
                counts.append(([("subject", "=", subject)], RATE_SUBJECT_CEILING))
        elif subject:
            counts.append(([("subject", "=", subject)], RATE_MAX_PER_SUBJECT))
        wait = 0
        for domain, limit in counts:
            # The newest ``limit`` failures: the oldest of them is the one
            # whose exit brings the count back under the limit.
            failures = self.sudo().search([*domain, *recent], limit=limit)
            if len(failures) < limit:
                continue
            left = (failures[-1].create_date + window - now).total_seconds()
            wait = max(wait, min(max(math.ceil(left), 1), RATE_WINDOW_SECONDS))
        return wait

    @api.model
    def _record_failure(self, ip, subject, route):
        """Count one failure of ``route`` for ``ip`` and the hashed ``subject``.

        The lock rows of the request's keys are rewritten, which refuses the
        concurrent requests whose snapshot misses this failure.
        """
        self.sudo().create({"ip": ip, "subject": subject or False, "route": route})
        self.env["erplibre.mobile.pairing.lock"]._touch(self._lock_keys(ip, subject))

    @api.autovacuum
    def _gc_attempts(self):
        """Delete the failures older than one day, far outside the window."""
        self.sudo().search(
            [("create_date", "<", fields.Datetime.now() - timedelta(days=1))]
        ).unlink()

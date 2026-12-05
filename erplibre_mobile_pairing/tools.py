# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import calendar
import hashlib
import secrets
from urllib.parse import quote, urlencode

# Version of the erplibre://pair URI; the app refuses any other value.
PAIRING_URI_VERSION = 1


def hash_secret(value):
    """Return the SHA-256 hex digest of the string ``value``."""
    return hashlib.sha256(value.encode()).hexdigest()


def new_code():
    """Return a random one-time pairing code: 32 URL-safe characters."""
    return secrets.token_urlsafe(24)


def new_topic(prefix):
    """Return ``prefix`` followed by 22 random URL-safe characters."""
    return prefix + secrets.token_urlsafe(16)


def build_pairing_uri(url, db, code, deadline):
    """Return the erplibre://pair URI that the pairing QR code encodes.

    ``deadline`` is a naive UTC datetime, sent as Unix seconds in ``exp``.
    Every value is percent-encoded, ``/`` and space included.
    """
    query = urlencode(
        {
            "v": PAIRING_URI_VERSION,
            "url": url,
            "db": db,
            "code": code,
            "exp": calendar.timegm(deadline.timetuple()),
        },
        quote_via=quote,
    )
    return f"erplibre://pair?{query}"


def to_iso(dt):
    """Format the naive UTC datetime ``dt`` as ISO 8601; ``None`` if falsy."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None

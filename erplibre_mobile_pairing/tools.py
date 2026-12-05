# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import calendar
import hashlib
import ipaddress
import secrets
from urllib.parse import quote, urlencode

# Version of the erplibre://pair URI; the app refuses any other value.
PAIRING_URI_VERSION = 1


def hash_secret(value):
    """Return the SHA-256 hex digest of the string ``value``."""
    return hashlib.sha256(value.encode()).hexdigest()


def rate_ip(addr):
    """Return the client address ``addr`` as the rate limit counts it.

    An IPv4 address, or an IPv4 address mapped in IPv6, is the IPv4 address;
    an IPv6 address is its /64 network, the block one subscriber holds. A
    value that is not an address is returned unchanged.
    """
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return addr
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return str(ip)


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

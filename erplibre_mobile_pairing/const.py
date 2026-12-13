# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import re
from datetime import timedelta

# Every setting lives in ir.config_parameter under ICP_PREFIX + its DEFAULTS key.
ICP_PREFIX = "erplibre_mobile_pairing."

DEFAULTS = {
    "key_lifetime_days": 30,
    "reconfirm_days": 90,
    "auto_sync": False,
    "poll_interval_minutes": 5,
    "ntfy_url": "",
    # The server posts with the publish token; the phones receive only the
    # subscribe token, which must be read-only on the topics.
    "ntfy_publish_token": "",
    "ntfy_subscribe_token": "",
    "ntfy_topic_prefix": "erplibre-",
    "revoke_offers_password_reset": False,
    "block_revoked_hardware": False,
}

# Inclusive (min, max) in days. The app renews a key once less than 5 days
# remain: a shorter lifetime would renew it at every sync, and each renewal
# clears the registry cache of every worker.
KEY_LIFETIME_BOUNDS = (7, 365)
RECONFIRM_BOUNDS = (1, 3650)

# Minutes, as the selection keys stored by the settings screen.
POLL_INTERVALS = ("1", "5", "15", "30")

# The prefix starts every ntfy topic name; ntfy accepts only these characters.
TOPIC_PREFIX_RE = re.compile(r"^[A-Za-z0-9_-]{0,32}$")

# A pending pairing code is single use and valid this long after issue.
CODE_VALIDITY = timedelta(minutes=10)

# Rate limit of the pairing routes: failures counted over a sliding window.
# An address counts all its failures. A hashed subject sent with an address
# counts the failures of that (subject, address) pair, so the failures of one
# address never refuse the subject elsewhere; once the subject gathers
# RATE_SUBJECT_SPREAD failures from all addresses, an address that already
# failed on it is refused, and once it gathers RATE_SUBJECT_CEILING, every
# address is. A subject sent without an address counts alone.
RATE_WINDOW_SECONDS = 900
RATE_MAX_PER_IP = 10
RATE_MAX_PER_SUBJECT = 5
RATE_SUBJECT_SPREAD = 50
RATE_SUBJECT_CEILING = 200
# Seconds a request waits for a rate-limit key that a concurrent request
# holds, then the wait answered when the key is still held.
LOCK_WAIT_SECONDS = 1
LOCK_BUSY_RETRY_SECONDS = 1

DEFAULT_DEVICE_NAME = "Mobile device"

# Version of the HTTP contract the mobile app checks before pairing.
API_VERSION = 1

# ntfy signal: the body posted to a device topic, the bound on each post, the
# bound on all the posts of one transaction, the most recently active devices
# of a user that are signalled, and the key of the per-transaction set in
# ``cr.postcommit.data``.
NTFY_MESSAGE = "changed"
NTFY_TIMEOUT_SECONDS = 3
NTFY_DEADLINE_SECONDS = 10
NTFY_MAX_DEVICES_PER_USER = 10
NTFY_POSTCOMMIT_KEY = "erplibre_mobile_pairing.ntfy"

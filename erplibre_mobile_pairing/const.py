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

# Rate limit of the pairing routes: failures counted over a sliding window,
# per client address and per hashed subject (login or code).
RATE_WINDOW_SECONDS = 900
RATE_MAX_PER_IP = 10
RATE_MAX_PER_SUBJECT = 5

DEFAULT_DEVICE_NAME = "Mobile device"

# Version of the HTTP contract the mobile app checks before pairing.
API_VERSION = 1

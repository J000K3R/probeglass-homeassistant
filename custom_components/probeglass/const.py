"""Constants for the ProbeGlass integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "probeglass"

# The dashboard itself refreshes about this often; asking more often would only
# repeat the same answer, since most sensors probe once a minute.
DEFAULT_SCAN_INTERVAL: Final = timedelta(seconds=30)

# The statuses ProbeGlass reports for a sensor.
STATUS_UP: Final = "up"
STATUS_WARN: Final = "warn"
STATUS_DOWN: Final = "down"
STATUS_PAUSED: Final = "paused"
STATUS_UNKNOWN: Final = "unknown"
STATUSES: Final = [STATUS_UP, STATUS_WARN, STATUS_DOWN, STATUS_PAUSED, STATUS_UNKNOWN]

# Why a down sensor is excused: a maintenance window, or a parent that is down.
EXCUSES: Final = ["none", "maintenance", "dependency"]

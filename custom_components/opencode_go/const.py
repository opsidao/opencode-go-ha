"""Constants for the OpenCode Go integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "opencode_go"
NAME: Final = "OpenCode Go"

CONF_API_KEY: Final = "api_key"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_SCAN_INTERVAL: Final = timedelta(minutes=5)
MIN_SCAN_INTERVAL: Final = timedelta(minutes=1)
MAX_SCAN_INTERVAL: Final = timedelta(hours=24)

MANUFACTURER: Final = "OpenCode"
MODEL: Final = "Go"

# Translation keys, one per API meter.
METER_ROLLING: Final = "rolling"
METER_WEEKLY: Final = "weekly"
METER_MONTHLY: Final = "monthly"

"""Constants for the OpenCode Go integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "opencode_go"

# Name shown in the Marketplace / integrations page (manifest.json and hacs.json
# carry the same string). The DEVICE stays short on purpose: entity_ids derive
# from it, and "sensor.opencode_go_5_hour_usage" beats
# "sensor.opencode_go_usage_metrics_5_hour_usage" in every dashboard.
NAME: Final = "OpenCode Go Usage Metrics"
DEVICE_NAME: Final = "OpenCode Go"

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

"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from custom_components.opencode_go.const import CONF_API_KEY

pytest_plugins = ["pytest_homeassistant_custom_component"]

API_KEY = "oc_sk_test_key"

USAGE_PAYLOAD = {
    "usage": {
        "rolling": {"status": "ok", "percent": 2, "resetsAt": "2026-12-10T15:12:16.000Z"},
        "weekly": {"status": "ok", "percent": 1, "resetsAt": "2026-12-14T00:00:00.000Z"},
        "monthly": {"status": "ok", "percent": 0, "resetsAt": "2027-01-09T13:40:39.000Z"},
    }
}

RATE_LIMITED_PAYLOAD = {
    "usage": {
        "rolling": {"status": "ok", "percent": 40, "resetsAt": "2026-12-10T15:12:16.000Z"},
        "weekly": {
            "status": "rate-limited",
            "percent": 100,
            "resetsAt": "2026-12-14T00:00:00.000Z",
        },
        "monthly": {"status": "ok", "percent": 12, "resetsAt": "2027-01-09T13:40:39.000Z"},
    }
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading the custom integration in every test."""
    yield


@pytest.fixture
def config_data() -> dict[str, str]:
    """Return config entry data."""
    return {CONF_API_KEY: API_KEY}

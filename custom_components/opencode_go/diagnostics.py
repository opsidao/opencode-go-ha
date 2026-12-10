"""Diagnostics support for the OpenCode Go integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import OpenCodeGoConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: OpenCodeGoConfigEntry
) -> dict[str, Any]:
    """Return diagnostics, with the API key redacted."""
    coordinator = entry.runtime_data
    meters = coordinator.data or {}
    return {
        "entry": {
            "title": entry.title,
            "options": dict(entry.options),
        },
        "meters": {
            key: {
                "percent": meter.percent,
                "status": meter.status,
                "resets_at": meter.resets_at.isoformat() if meter.resets_at else None,
            }
            for key, meter in meters.items()
        },
        "last_update_success": coordinator.last_update_success,
    }

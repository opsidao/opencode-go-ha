"""The OpenCode Go integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import OpenCodeGoCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

type OpenCodeGoConfigEntry = ConfigEntry[OpenCodeGoCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: OpenCodeGoConfigEntry) -> bool:
    """Set up OpenCode Go from a config entry."""
    coordinator = OpenCodeGoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_reload_on_options_change))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OpenCodeGoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_on_options_change(
    hass: HomeAssistant, entry: OpenCodeGoConfigEntry
) -> None:
    """Apply a new poll interval without asking the user to restart."""
    await hass.config_entries.async_reload(entry.entry_id)

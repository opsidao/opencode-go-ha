"""Data update coordinator for the OpenCode Go integration."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    AuthError,
    CannotConnectError,
    Meter,
    SubscriptionError,
    UsageError,
    async_fetch_usage,
)
from .const import CONF_API_KEY, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class OpenCodeGoCoordinator(DataUpdateCoordinator[dict[str, Meter]]):
    """Poll the OpenCode Go usage endpoint."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise the coordinator from a config entry."""
        minutes = entry.options.get(CONF_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=(
                timedelta(minutes=float(minutes))
                if isinstance(minutes, (int, float))
                else DEFAULT_SCAN_INTERVAL
            ),
        )
        self.entry = entry
        self._api_key: str = entry.data[CONF_API_KEY]

    async def _async_update_data(self) -> dict[str, Meter]:
        """Fetch the usage meters."""
        session = async_get_clientsession(self.hass)
        try:
            return await async_fetch_usage(session, self._api_key)
        except AuthError as err:
            # Surfacing this as a failed update keeps the last known values
            # visible while the user is prompted to reauthenticate.
            raise UpdateFailed("API key is no longer valid") from err
        except SubscriptionError as err:
            raise UpdateFailed(f"No active OpenCode Go subscription: {err}") from err
        except (CannotConnectError, UsageError) as err:
            raise UpdateFailed(f"Could not read OpenCode Go usage: {err}") from err

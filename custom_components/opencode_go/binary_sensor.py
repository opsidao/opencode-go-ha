"""Binary sensor platform for the OpenCode Go integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenCodeGoConfigEntry
from .coordinator import OpenCodeGoCoordinator
from .entity import OpenCodeGoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OpenCodeGoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the rate-limit binary sensor."""
    async_add_entities([OpenCodeGoRateLimitedSensor(entry.runtime_data)])


class OpenCodeGoRateLimitedSensor(OpenCodeGoEntity, BinarySensorEntity):
    """On when any usage limit is used up."""

    _attr_translation_key = "rate_limited"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: OpenCodeGoCoordinator) -> None:
        """Initialise the binary sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_rate_limited"

    @property
    def is_on(self) -> bool:
        """Return True when at least one meter reports rate-limited."""
        if not self.coordinator.data:
            return False
        return any(meter.rate_limited for meter in self.coordinator.data.values())

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        """List the meters that are currently limited."""
        limited = [
            key for key, meter in (self.coordinator.data or {}).items() if meter.rate_limited
        ]
        return {"limited_meters": limited}

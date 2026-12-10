"""Shared entity helpers for the OpenCode Go integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_NAME, DOMAIN, MANUFACTURER, MODEL
from .coordinator import OpenCodeGoCoordinator


class OpenCodeGoEntity(CoordinatorEntity[OpenCodeGoCoordinator]):
    """Base class wiring an entity to the coordinator and its device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: OpenCodeGoCoordinator) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=DEVICE_NAME,
            manufacturer=MANUFACTURER,
            model=MODEL,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://opencode.ai/console/go",
        )

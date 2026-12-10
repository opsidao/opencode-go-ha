"""Sensor platform for the OpenCode Go integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OpenCodeGoConfigEntry
from .api import Meter
from .coordinator import OpenCodeGoCoordinator
from .entity import OpenCodeGoEntity

_METER_ORDER = ("rolling", "weekly", "monthly")


@dataclass(frozen=True, kw_only=True)
class OpenCodeGoSensorDescription(SensorEntityDescription):
    """Describes an OpenCode Go sensor and how to read it."""

    value_fn: Callable[[dict[str, Meter]], int | datetime | None]
    attributes_fn: Callable[[dict[str, Meter]], dict[str, str | None]] | None = None


def _percent(key: str) -> Callable[[dict[str, Meter]], int | None]:
    return lambda data: data[key].percent if key in data else None


def _reset_attributes(key: str) -> Callable[[dict[str, Meter]], dict[str, str | None]]:
    def _attrs(data: dict[str, Meter]) -> dict[str, str | None]:
        meter = data.get(key)
        if meter is None:
            return {}
        return {
            "status": meter.status,
            "resets_at": meter.resets_at.isoformat() if meter.resets_at else None,
        }

    return _attrs


SENSOR_DESCRIPTIONS: tuple[OpenCodeGoSensorDescription, ...] = (
    OpenCodeGoSensorDescription(
        key="rolling",
        translation_key="rolling",
        icon="mdi:timer-sand",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_percent("rolling"),
        attributes_fn=_reset_attributes("rolling"),
    ),
    OpenCodeGoSensorDescription(
        key="weekly",
        translation_key="weekly",
        icon="mdi:calendar-week",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_percent("weekly"),
        attributes_fn=_reset_attributes("weekly"),
    ),
    OpenCodeGoSensorDescription(
        key="monthly",
        translation_key="monthly",
        icon="mdi:calendar-month",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_percent("monthly"),
        attributes_fn=_reset_attributes("monthly"),
    ),
    OpenCodeGoSensorDescription(
        key="rolling_reset",
        translation_key="rolling_reset",
        icon="mdi:restore",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data["rolling"].resets_at if "rolling" in data else None,
    ),
    OpenCodeGoSensorDescription(
        key="weekly_reset",
        translation_key="weekly_reset",
        icon="mdi:restore",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data["weekly"].resets_at if "weekly" in data else None,
    ),
    OpenCodeGoSensorDescription(
        key="monthly_reset",
        translation_key="monthly_reset",
        icon="mdi:restore",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data["monthly"].resets_at if "monthly" in data else None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OpenCodeGoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the OpenCode Go sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        OpenCodeGoSensor(coordinator, description) for description in SENSOR_DESCRIPTIONS
    )


class OpenCodeGoSensor(OpenCodeGoEntity, SensorEntity):
    """A usage percentage or a reset timestamp."""

    entity_description: OpenCodeGoSensorDescription

    def __init__(
        self,
        coordinator: OpenCodeGoCoordinator,
        description: OpenCodeGoSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> int | datetime | None:
        """Return the current value."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, str | None] | None:
        """Return the meter status and reset time alongside the percentage."""
        if self.entity_description.attributes_fn is None or not self.coordinator.data:
            return None
        return self.entity_description.attributes_fn(self.coordinator.data)

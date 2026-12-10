"""Tests for setup, entities and the coordinator."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.opencode_go.api import CannotConnectError, parse_usage
from custom_components.opencode_go.const import CONF_SCAN_INTERVAL, DOMAIN

from .conftest import RATE_LIMITED_PAYLOAD, USAGE_PAYLOAD

PATCH_COORDINATOR = "custom_components.opencode_go.coordinator.async_fetch_usage"


def _meters(payload: dict) -> dict:
    return parse_usage(payload)


async def test_setup_creates_expected_entities(hass: HomeAssistant, config_data) -> None:
    """The integration creates three percentages, three resets and one binary sensor."""
    entry = MockConfigEntry(domain=DOMAIN, data=config_data, entry_id="test", unique_id="abc")
    entry.add_to_hass(hass)

    with patch(PATCH_COORDINATOR, AsyncMock(return_value=_meters(USAGE_PAYLOAD))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registry = er.async_get(hass)
    entities = {
        item.entity_id: item for item in er.async_entries_for_config_entry(registry, entry.entry_id)
    }

    assert "sensor.opencode_go_5_hour_usage" in entities
    assert "sensor.opencode_go_weekly_usage" in entities
    assert "sensor.opencode_go_monthly_usage" in entities
    assert "binary_sensor.opencode_go_rate_limited" in entities

    usage = hass.states.get("sensor.opencode_go_5_hour_usage")
    assert usage is not None
    assert usage.state == "2"
    assert usage.attributes["unit_of_measurement"] == "%"
    assert usage.attributes["state_class"] == "measurement"
    assert usage.attributes["status"] == "ok"
    assert usage.attributes["resets_at"] == "2026-12-10T15:12:16+00:00"

    reset = hass.states.get("sensor.opencode_go_weekly_reset")
    assert reset is not None
    assert reset.state == "2026-12-14T00:00:00+00:00"

    limited = hass.states.get("binary_sensor.opencode_go_rate_limited")
    assert limited is not None
    assert limited.state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not hass.states.async_entity_ids(DOMAIN)


async def test_rate_limited_turns_binary_sensor_on(hass: HomeAssistant, config_data) -> None:
    """A rate-limited meter flips the problem sensor and lists itself."""
    entry = MockConfigEntry(domain=DOMAIN, data=config_data, entry_id="test", unique_id="abc")
    entry.add_to_hass(hass)

    with patch(PATCH_COORDINATOR, AsyncMock(return_value=_meters(RATE_LIMITED_PAYLOAD))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    limited = hass.states.get("binary_sensor.opencode_go_rate_limited")
    assert limited is not None
    assert limited.state == "on"
    assert limited.attributes["limited_meters"] == ["weekly"]


async def test_failed_refresh_does_not_set_up(hass: HomeAssistant, config_data) -> None:
    """A first refresh that cannot reach the API fails setup with a retry."""
    entry = MockConfigEntry(domain=DOMAIN, data=config_data, entry_id="test", unique_id="abc")
    entry.add_to_hass(hass)

    with patch(PATCH_COORDINATOR, AsyncMock(side_effect=CannotConnectError("boom"))):
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is not None


async def test_options_interval_is_used(hass: HomeAssistant, config_data) -> None:
    """The configured poll interval reaches the coordinator."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=config_data,
        options={CONF_SCAN_INTERVAL: 15},
        entry_id="test",
        unique_id="abc",
    )
    entry.add_to_hass(hass)

    with patch(PATCH_COORDINATOR, AsyncMock(return_value=_meters(USAGE_PAYLOAD))):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.runtime_data.update_interval.total_seconds() == 15 * 60

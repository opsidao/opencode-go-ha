"""Tests for the config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.opencode_go.api import AuthError, CannotConnectError, SubscriptionError
from custom_components.opencode_go.const import CONF_API_KEY, CONF_SCAN_INTERVAL, DOMAIN

from .conftest import API_KEY

PATCH_FLOW = "custom_components.opencode_go.config_flow.async_fetch_usage"


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    """A working key creates the entry."""
    with patch(PATCH_FLOW, AsyncMock(return_value={})):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: API_KEY}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_API_KEY: API_KEY}


@pytest.mark.parametrize(
    ("exception", "error"),
    [
        (AuthError("nope"), "invalid_auth"),
        (SubscriptionError("nope"), "no_subscription"),
        (CannotConnectError("nope"), "cannot_connect"),
    ],
)
async def test_user_flow_errors(hass: HomeAssistant, exception, error: str) -> None:
    """Each failure maps to its own error key."""
    with patch(PATCH_FLOW, AsyncMock(side_effect=exception)):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: API_KEY}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


async def test_empty_key_is_rejected(hass: HomeAssistant) -> None:
    """An empty key never reaches the network."""
    with patch(PATCH_FLOW, AsyncMock(return_value={})) as mocked:
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: "  "}
        )

    assert result["errors"] == {"base": "invalid_auth"}
    mocked.assert_not_called()


async def test_duplicate_key_is_aborted(hass: HomeAssistant) -> None:
    """The same key cannot be added twice."""
    with patch(PATCH_FLOW, AsyncMock(return_value={})):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        first = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: API_KEY}
        )
        assert first["type"] is FlowResultType.CREATE_ENTRY

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        second = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: API_KEY}
        )

    assert second["type"] is FlowResultType.ABORT
    assert second["reason"] == "already_configured"


async def test_reauth_flow(hass: HomeAssistant, config_data) -> None:
    """A new key replaces the old one."""
    entry = MockConfigEntry(domain=DOMAIN, data=config_data, entry_id="test", unique_id="abc")
    entry.add_to_hass(hass)

    with patch(PATCH_FLOW, AsyncMock(return_value={})):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={
                "source": config_entries.SOURCE_REAUTH,
                "entry_id": entry.entry_id,
                "unique_id": entry.unique_id,
            },
            data=entry.data,
        )
        assert result["step_id"] == "reauth_confirm"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: "oc_sk_new"}
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"


async def test_options_flow_sets_interval(hass: HomeAssistant, config_data) -> None:
    """The options flow stores a poll interval."""
    entry = MockConfigEntry(domain=DOMAIN, data=config_data, entry_id="test", unique_id="abc")
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 15}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SCAN_INTERVAL] == 15

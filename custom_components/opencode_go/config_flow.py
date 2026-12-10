"""Config flow for the OpenCode Go integration."""

from __future__ import annotations

import hashlib

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import AuthError, CannotConnectError, SubscriptionError, async_fetch_usage
from .const import (
    CONF_API_KEY,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    NAME,
)


def _unique_id_for(api_key: str) -> str:
    """Derive a stable, non-reversible id so the key is not stored as an id."""
    return hashlib.sha256(api_key.encode()).hexdigest()[:16]


class OpenCodeGoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenCode Go."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, str] | None = None) -> ConfigFlowResult:
        """Ask for the API key and verify it against the usage endpoint."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            errors = await self._async_validate(api_key)
            if not errors:
                await self.async_set_unique_id(_unique_id_for(api_key))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=NAME, data={CONF_API_KEY: api_key})

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
            description_placeholders={"url": "https://opencode.ai/console/api#personal-api-keys"},
        )

    async def async_step_reauth(self, entry_data: dict[str, str]) -> ConfigFlowResult:
        """Start a reauth flow when the stored key stops working."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Ask for a replacement key."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            errors = await self._async_validate(api_key)
            if not errors:
                return self.async_update_reload_and_abort(
                    reauth_entry, data={**reauth_entry.data, CONF_API_KEY: api_key}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
        )

    async def _async_validate(self, api_key: str) -> dict[str, str]:
        """Return a dict of errors (empty when the key works)."""
        if not api_key:
            return {"base": "invalid_auth"}
        session = async_get_clientsession(self.hass)
        try:
            await async_fetch_usage(session, api_key)
        except AuthError:
            return {"base": "invalid_auth"}
        except SubscriptionError:
            return {"base": "no_subscription"}
        except CannotConnectError:
            return {"base": "cannot_connect"}
        return {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return OpenCodeGoOptionsFlow()


class OpenCodeGoOptionsFlow(OptionsFlow):
    """Options: how often to poll."""

    async def async_step_init(self, user_input: dict[str, int] | None = None) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = int(
            self.config_entry.options.get(
                CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL.total_seconds() / 60
            )
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_SCAN_INTERVAL, default=current): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL.total_seconds() / 60,
                            max=MAX_SCAN_INTERVAL.total_seconds() / 60,
                            step=1,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    )
                }
            ),
        )

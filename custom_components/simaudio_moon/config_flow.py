"""Set up a MOON device by entering its address and, optionally, a name."""

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MoonApi, MoonApiError
from .const import DOMAIN


def device_id(status: dict, host: str) -> str:
    """The serial number identifies the device; fall back to its address if a model doesn't report one."""
    return status.get("serial_num") or host


class MoonConfigFlow(ConfigFlow, domain=DOMAIN):
    """The dialogs for adding a MOON device and changing its address."""

    VERSION = 1

    async def _read_status(self, host: str) -> dict | None:
        """The device's status, or None if it can't be reached."""
        try:
            return await MoonApi(async_get_clientsession(self.hass), host).status()
        except MoonApiError:
            return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input:
            host = user_input[CONF_HOST].strip()
            if (status := await self._read_status(host)) is None:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(device_id(status, host))
                # Already set up: just update its address, in case it changed.
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                name = (user_input.get(CONF_NAME) or "").strip() or status.get("model") or "MOON"
                return self.async_create_entry(title=name, data={CONF_HOST: host})

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str, vol.Optional(CONF_NAME): str}),
                user_input,
            ),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change the address, for example after the device got a new IP address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input:
            host = user_input[CONF_HOST].strip()
            if (status := await self._read_status(host)) is None:
                errors["base"] = "cannot_connect"
            else:
                if status.get("serial_num"):  # make sure it's the same device
                    await self.async_set_unique_id(device_id(status, host))
                    self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(entry, data_updates={CONF_HOST: host})

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}), user_input or entry.data
            ),
            errors=errors,
        )

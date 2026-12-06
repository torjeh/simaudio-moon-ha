"""Diagnostics download: what the device reports, for troubleshooting and adding new models."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import MoonConfigEntry

TO_REDACT = {CONF_HOST, "serial_num"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: MoonConfigEntry) -> dict[str, Any]:
    data = entry.runtime_data.data
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "status": async_redact_data(data["status"], TO_REDACT),
        "adc": data["adc"],
    }

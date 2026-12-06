"""Reads the device's status and measurements once a minute."""

import logging
from typing import TypedDict

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MoonApi, MoonApiError
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class MoonData(TypedDict):
    """What the device reported in the latest reading."""

    status: dict
    adc: dict[str, dict]


# A config entry for one MOON device; entry.runtime_data holds its coordinator.
type MoonConfigEntry = ConfigEntry[MoonCoordinator]


class MoonCoordinator(DataUpdateCoordinator[MoonData]):
    """Reads the device in one place, so all its entities share a single request per minute."""

    config_entry: MoonConfigEntry

    def __init__(self, hass: HomeAssistant, entry: MoonConfigEntry, api: MoonApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            always_update=False,
        )
        self.api = api

    async def _async_update_data(self) -> MoonData:
        try:
            return {"status": await self.api.status(), "adc": await self.api.adc()}
        except MoonApiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

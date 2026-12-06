"""The MOON by Simaudio integration."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import MoonApi
from .const import CARD_URL, DOMAIN
from .coordinator import MoonConfigEntry, MoonCoordinator

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and load it on every dashboard."""
    card = Path(__file__).parent / "simaudio-moon-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    add_extra_js_url(hass, CARD_URL)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MoonConfigEntry) -> bool:
    """Set up one MOON device. If it can't be read, Home Assistant retries later by itself."""
    api = MoonApi(async_get_clientsession(hass), entry.data[CONF_HOST])
    coordinator = MoonCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MoonConfigEntry) -> bool:
    """Remove one MOON device's entities, e.g. when it's deleted or reloaded."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

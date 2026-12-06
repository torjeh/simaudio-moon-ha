"""Media player: power, volume up/down and mute.

The device only offers volume steps and front-panel key presses, so there's no volume slider.
"""

from collections.abc import Awaitable
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import MoonApiError
from .const import DOMAIN
from .coordinator import MoonConfigEntry, MoonCoordinator
from .entity import MoonEntity

# Send one command at a time; the device's interface is fragile.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: MoonConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    # Only devices with volume control (like the 491) get a media player; a power amp doesn't.
    if "volume" in entry.runtime_data.data["status"]:
        async_add_entities([MoonMediaPlayer(entry.runtime_data)])


class MoonMediaPlayer(MoonEntity, MediaPlayerEntity):
    """The device itself: on/standby, current input, volume steps and mute."""

    _attr_name = None  # use the device name
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_supported_features = (
        MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
    )

    def __init__(self, coordinator: MoonCoordinator) -> None:
        super().__init__(coordinator, "media_player")

    @property
    def _status(self) -> dict:
        return self.coordinator.data["status"]

    @property
    def state(self) -> MediaPlayerState:
        return MediaPlayerState.ON if self._status.get("state") == "turned_on" else MediaPlayerState.OFF

    @property
    def is_volume_muted(self) -> bool:
        return self._status.get("mute") == "Muted"

    @property
    def source(self) -> str | None:
        return self._status.get("input")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        # The device's own volume number, e.g. "25.0".
        return {"moon_volume": self._status.get("volume")}

    async def _send(self, command: Awaitable[None]) -> None:
        """Send a command, then read the device again so the change shows right away."""
        try:
            await command
        except MoonApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        await self.coordinator.async_request_refresh()

    # The standby and mute keys toggle, so only press them when the state needs to change.

    async def async_turn_on(self) -> None:
        if self.state == MediaPlayerState.OFF:
            await self._send(self.coordinator.api.press("standby"))

    async def async_turn_off(self) -> None:
        if self.state == MediaPlayerState.ON:
            await self._send(self.coordinator.api.press("standby"))

    async def async_mute_volume(self, mute: bool) -> None:
        if mute != self.is_volume_muted:
            await self._send(self.coordinator.api.press("mute"))

    async def async_volume_up(self) -> None:
        await self._send(self.coordinator.api.volume("volume_plus"))

    async def async_volume_down(self) -> None:
        await self._send(self.coordinator.api.volume("volume_minus"))

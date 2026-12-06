"""Client for the undocumented HTTP API used by the MOON diagnostics page (port 50003)."""

import asyncio
import json
from typing import Any

import aiohttp

PORT = 50002
# Generous timeout: the device's API has crashed when a client hung up early.
TIMEOUT = aiohttp.ClientTimeout(total=15)


class MoonApiError(Exception):
    """The device didn't answer, or answered with an error."""


class MoonApi:
    """Reads and controls one MOON device. Each method is one request to the device."""

    def __init__(self, session: aiohttp.ClientSession, host: str) -> None:
        self._session = session
        self._url = f"http://{host}:{PORT}/api"
        self._lock = asyncio.Lock()

    async def _call(self, endpoint: str, **params: str) -> Any:
        # The device's API is fragile: send one request at a time, with a short pause after each.
        async with self._lock:
            try:
                async with self._session.get(
                    f"{self._url}/{endpoint}", params=params, timeout=TIMEOUT
                ) as resp:
                    text = await resp.text()
                data = json.loads(text) if text else {}
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                # Some errors (like a timeout) have no message; then their type says what happened.
                raise MoonApiError(str(err) or type(err).__name__) from err
            finally:
                await asyncio.sleep(0.25)
        if isinstance(data, dict) and "error" in data:
            raise MoonApiError(data["error"])
        return data

    async def _get(self, path: str) -> Any:
        return await self._call("getData", path=path, roles="value")

    async def _set(self, path: str, value: dict) -> None:
        await self._call("setData", path=path, roles="value", value=json.dumps(value, separators=(",", ":")))

    async def status(self) -> dict:
        """Model, serial, firmware, power state, volume, mute, input, ..."""
        return await self._get("status/all")

    async def adc(self) -> dict[str, dict]:
        """Temperatures and voltages: {"main_temp": {"value": 51.0, "min": -5.0, "max": 85.0}, ...}"""
        data = await self._get("adc")
        return {item["adc"]: item for item in data.get("adc_list", [])}

    async def press(self, key: str) -> None:
        """Front-panel key: standby, mute, input-left, input-right, setup or ok."""
        await self._set("keysim", {"source": "keypad", "keypad": key})

    async def volume(self, action: str) -> None:
        """volume_plus or volume_minus."""
        await self._set("volume", {"type": "action", "action": action})

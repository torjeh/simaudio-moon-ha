"""A fake MOON 491 for the tests. Readings come from a real 491; addresses and serials are made up."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_component

import custom_components.simaudio_moon  # noqa: F401  (so the patches below can find it)

HOST = "192.0.2.10"
API = f"http://{HOST}:50002/api"

STATUS = {
    "model": "MOON 491",
    "serial_num": "000A00000491",
    "version": "1.3.6",
    "state": "turned_on",
    "volume": "25.0",
    "mute": "Unmuted",
    "input": "MiND",
    "audio_detect": "Audio",
    "dc_protect": "OK",
}

ADC = {
    "adc_list": [
        {"adc": "analog_-15V", "value": -15.065, "min": -16.5, "max": -13.5},
        {"adc": "analog_15V", "value": 14.931, "min": 13.5, "max": 16.5},
        {"adc": "analog_temp", "value": 45.348, "min": -5.0, "max": 75.0},
        {"adc": "main_3V3", "value": 3.247, "min": 3.006, "max": 3.674},
        {"adc": "main_temp", "value": 51.0, "min": -5.0, "max": 85.0},
    ]
}


@pytest.fixture(autouse=True)
def setup(hass, enable_custom_integrations):
    # Skip the pause between requests, and stub the web server the card is served from.
    mock_component(hass, "frontend")
    mock_component(hass, "http")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with (
        patch("custom_components.simaudio_moon.api.asyncio.sleep"),
        patch("custom_components.simaudio_moon.add_extra_js_url"),
    ):
        yield


def fake_device(aioclient_mock, api, status, adc):
    aioclient_mock.get(f"{api}/getData", params={"path": "status/all", "roles": "value"}, json=status)
    aioclient_mock.get(f"{api}/getData", params={"path": "adc", "roles": "value"}, json=adc)
    aioclient_mock.get(f"{api}/setData", json={})
    return aioclient_mock


@pytest.fixture
def device(aioclient_mock):
    return fake_device(aioclient_mock, API, STATUS, ADC)


@pytest.fixture
def entry():
    return MockConfigEntry(
        domain="simaudio_moon", title="MOON 491", unique_id=STATUS["serial_num"], data={"host": HOST}
    )

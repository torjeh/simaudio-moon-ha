"""Tests against fake devices (see conftest.py)."""

import json

import pytest
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from custom_components.simaudio_moon.diagnostics import async_get_config_entry_diagnostics

from .conftest import ADC, API, HOST, STATUS, fake_device


async def setup_flow(hass, user_input):
    result = await hass.config_entries.flow.async_init("simaudio_moon", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input)
    await hass.async_block_till_done()
    return result


async def setup_entry(hass, entry):
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_uses_reported_model_as_name(hass, device):
    result = await setup_flow(hass, {"host": HOST})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "MOON 491"
    assert result["data"] == {"host": HOST}
    assert hass.states.get("sensor.moon_491_main_temperature").state == "51.0"


async def test_setup_with_own_name(hass, device):
    result = await setup_flow(hass, {"host": HOST, "name": "Living room streamer"})
    assert result["title"] == "Living room streamer"
    assert hass.states.get("sensor.living_room_streamer_main_temperature").state == "51.0"
    [device_entry] = dr.async_entries_for_config_entry(dr.async_get(hass), result["result"].entry_id)
    assert device_entry.name == "Living room streamer"
    assert device_entry.model == "MOON 491"


async def test_setup_cannot_connect(hass, aioclient_mock):
    aioclient_mock.get(f"{API}/getData", exc=TimeoutError())
    result = await setup_flow(hass, {"host": HOST})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_setup_same_device_twice(hass, device, entry):
    entry.add_to_hass(hass)
    result = await setup_flow(hass, {"host": HOST})
    assert result["reason"] == "already_configured"


async def test_setup_same_device_at_new_address(hass, aioclient_mock, entry):
    """Adding a device again from its new address updates the existing one."""
    fake_device(aioclient_mock, "http://192.0.2.99:50002/api", STATUS, ADC)
    entry.add_to_hass(hass)
    result = await setup_flow(hass, {"host": "192.0.2.99"})
    assert result["reason"] == "already_configured"
    assert entry.data["host"] == "192.0.2.99"


async def test_entities(hass, device, entry):
    await setup_entry(hass, entry)

    temp = hass.states.get("sensor.moon_491_main_temperature")
    assert temp.state == "51.0"
    assert temp.attributes["max"] == 85.0
    assert hass.states.get("sensor.moon_491_analog_15v").state == "14.931"
    assert hass.states.get("sensor.moon_491_analog_minus_15v").state == "-15.065"
    assert hass.states.get("sensor.moon_491_input").state == "MiND"

    player = hass.states.get("media_player.moon_491")
    assert player.state == "on"
    assert player.attributes["moon_volume"] == "25.0"
    assert player.attributes["is_volume_muted"] is False


async def test_commands(hass, device, entry):
    await setup_entry(hass, entry)
    player = {"entity_id": "media_player.moon_491"}

    await hass.services.async_call("media_player", "volume_up", player, blocking=True)
    await hass.services.async_call("media_player", "turn_on", player, blocking=True)  # already on: nothing sent
    await hass.services.async_call("media_player", "volume_mute", {**player, "is_volume_muted": True}, blocking=True)

    sent = [
        (url.query["path"], json.loads(url.query["value"]))
        for _, url, _, _ in device.mock_calls
        if url.path.endswith("/setData")
    ]
    assert sent == [
        ("volume", {"type": "action", "action": "volume_plus"}),
        ("keysim", {"source": "keypad", "keypad": "mute"}),
    ]


async def test_amplifier(hass, aioclient_mock):
    """A MOON 461 power amp. Readings are from a real 461."""
    status = {"model": "MOON 461", "serial_num": "000A00000461", "version": "1.1.0", "state": "standby",
              "input": "Unbalanced", "output": "stereo", "power-mode": "low-power", "audio_detect": "Silence"}
    adc = {"adc_list": [
        {"adc": "ampr_temp2", "value": 29.831, "min": -5.0, "max": 110.0},
        {"adc": "ampl_-52v", "value": 0.032, "min": -57.0, "max": -47.0},
        {"adc": "main_temp", "value": 39.375, "min": -5.0, "max": 110.0},
        {"adc": "3v3", "value": 3.256, "min": 3.1, "max": 3.6},
    ]}
    fake_device(aioclient_mock, "http://192.0.2.20:50002/api", status, adc)

    result = await setup_flow(hass, {"host": "192.0.2.20"})
    assert result["title"] == "MOON 461"
    assert hass.states.get("sensor.moon_461_right_amp_temperature_2").state == "29.831"
    assert hass.states.get("sensor.moon_461_left_amp_minus_52v").state == "0.032"
    assert hass.states.get("sensor.moon_461_power_mode").state == "low-power"
    assert hass.states.async_entity_ids("media_player") == []  # no volume on the amp


async def test_model_reporting_less(hass, aioclient_mock):
    """A model without serial number, firmware version or mute still sets up."""
    status = {"model": "MOON 371", "state": "turned_on", "volume": "30.0", "input": "Optical"}
    fake_device(aioclient_mock, API, status, {})  # and no measurements

    result = await setup_flow(hass, {"host": HOST})
    assert result["result"].unique_id == HOST
    player = hass.states.get("media_player.moon_371")
    assert player.state == "on"
    assert player.attributes["is_volume_muted"] is False
    assert hass.states.async_entity_ids("sensor") == ["sensor.moon_371_power_state", "sensor.moon_371_input"]


async def test_channel_missing_from_a_reading(hass, device, entry):
    await setup_entry(hass, entry)
    device.clear_requests()
    fake_device(device, API, STATUS, {"adc_list": [a for a in ADC["adc_list"] if a["adc"] != "main_temp"]})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.moon_491_main_temperature").state == "unavailable"
    assert hass.states.get("sensor.moon_491_analog_temperature").state == "45.348"


async def test_reconfigure_to_new_address(hass, aioclient_mock, entry):
    """The device moved to a new IP address."""
    fake_device(aioclient_mock, API, STATUS, ADC)
    fake_device(aioclient_mock, "http://192.0.2.99:50002/api", STATUS, ADC)
    await setup_entry(hass, entry)

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "192.0.2.99"})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["host"] == "192.0.2.99"


async def test_reconfigure_to_another_device(hass, aioclient_mock, entry):
    fake_device(aioclient_mock, API, STATUS, ADC)
    fake_device(aioclient_mock, "http://192.0.2.99:50002/api", {**STATUS, "serial_num": "000A00000999"}, ADC)
    await setup_entry(hass, entry)

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "192.0.2.99"})
    assert result["reason"] == "unique_id_mismatch"
    assert entry.data["host"] == HOST


async def test_diagnostics_hide_address_and_serial(hass, device, entry):
    await setup_entry(hass, entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["entry"]["host"] == "**REDACTED**"
    assert diagnostics["status"]["serial_num"] == "**REDACTED**"
    assert diagnostics["status"]["model"] == "MOON 491"
    assert diagnostics["adc"]["main_temp"]["value"] == 51.0


async def test_failed_command_gives_clear_error(hass, aioclient_mock, entry):
    aioclient_mock.get(f"{API}/getData", params={"path": "status/all", "roles": "value"}, json=STATUS)
    aioclient_mock.get(f"{API}/getData", params={"path": "adc", "roles": "value"}, json=ADC)
    aioclient_mock.get(f"{API}/setData", exc=TimeoutError())
    await setup_entry(hass, entry)

    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "media_player", "volume_up", {"entity_id": "media_player.moon_491"}, blocking=True
        )
    assert err.value.translation_key == "command_failed"
    assert err.value.translation_placeholders == {"error": "TimeoutError"}


async def test_unload(hass, device, entry):
    await setup_entry(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert hass.states.get("sensor.moon_491_main_temperature").state == "unavailable"


async def test_device_stops_answering(hass, device, entry):
    await setup_entry(hass, entry)
    device.clear_requests()
    device.get(f"{API}/getData", exc=TimeoutError())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.moon_491_main_temperature").state == "unavailable"


async def test_device_returns_error(hass, aioclient_mock):
    """The device answers, but with an error message instead of data."""
    aioclient_mock.get(f"{API}/getData", json={"error": "Unknown path"})
    result = await setup_flow(hass, {"host": HOST})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_power_and_volume_down(hass, aioclient_mock, entry):
    fake_device(aioclient_mock, API, {**STATUS, "state": "standby"}, ADC)
    await setup_entry(hass, entry)
    player = {"entity_id": "media_player.moon_491"}
    assert hass.states.get("media_player.moon_491").state == "off"

    await hass.services.async_call("media_player", "turn_off", player, blocking=True)  # already off: nothing sent
    await hass.services.async_call("media_player", "turn_on", player, blocking=True)
    await hass.services.async_call("media_player", "volume_down", player, blocking=True)

    sent = [json.loads(url.query["value"]) for _, url, _, _ in aioclient_mock.mock_calls if url.path.endswith("/setData")]
    assert sent == [
        {"source": "keypad", "keypad": "standby"},
        {"type": "action", "action": "volume_minus"},
    ]


async def test_reconfigure_cannot_connect(hass, aioclient_mock, entry):
    fake_device(aioclient_mock, API, STATUS, ADC)
    aioclient_mock.get("http://192.0.2.99:50002/api/getData", exc=TimeoutError())
    await setup_entry(hass, entry)

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "192.0.2.99"})
    assert result["errors"] == {"base": "cannot_connect"}

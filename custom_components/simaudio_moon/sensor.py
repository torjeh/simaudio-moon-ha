"""Sensors: every temperature and voltage the device measures, plus a few status fields."""

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfElectricPotential, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MoonConfigEntry, MoonCoordinator
from .entity import MoonEntity

# Data comes from the coordinator, so the sensors never update in parallel themselves.
PARALLEL_UPDATES = 0

# Status field -> translation key (names and icons are in strings.json and icons.json).
STATUS_FIELDS = {
    "state": "power_state",
    "input": "input",
    "audio_detect": "audio_detect",
    "dc_protect": "dc_protection",
    "power-mode": "power_mode",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: MoonConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [AdcSensor(coordinator, adc) for adc in coordinator.data["adc"]]
        + [
            StatusSensor(coordinator, field, key)
            for field, key in STATUS_FIELDS.items()
            if field in coordinator.data["status"]
        ]
    )


def adc_name(adc: str) -> str:
    """Readable name for a channel the device reports.

    "main_temp" -> "Main temperature", "analog_-15V" -> "Analog minus 15V",
    "ampr_temp2" -> "Right amp temperature 2"
    """
    name = adc.replace("_temp", " temperature ").replace("ampl", "left amp").replace("ampr", "right amp")
    name = " ".join(name.replace("-", "minus ").replace("_", " ").split())
    return name[0].upper() + name[1:]


class AdcSensor(MoonEntity, SensorEntity):
    """A temperature or voltage, with the device's allowed min/max as attributes.

    Each model reports its own set of channels, so names come from the device rather than
    from translations.
    """

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MoonCoordinator, adc: str) -> None:
        super().__init__(coordinator, f"adc_{adc}")
        self._adc = adc
        self._attr_name = adc_name(adc)
        if "_temp" in adc:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        else:
            self._attr_device_class = SensorDeviceClass.VOLTAGE
            self._attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        # A channel missing from one reading shows as unavailable instead of failing.
        return super().available and self._adc in self.coordinator.data["adc"]

    @property
    def native_value(self) -> float:
        return self.coordinator.data["adc"][self._adc]["value"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        reading = self.coordinator.data["adc"][self._adc]
        return {"min": reading.get("min"), "max": reading.get("max")}


class StatusSensor(MoonEntity, SensorEntity):
    """A text field from the device's status."""

    def __init__(self, coordinator: MoonCoordinator, field: str, translation_key: str) -> None:
        super().__init__(coordinator, f"status_{field}")
        self._field = field
        self._attr_translation_key = translation_key

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data["status"].get(self._field)

"""Base class for all MOON entities: puts them on one device per MOON component."""

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import MoonCoordinator


class MoonEntity(CoordinatorEntity[MoonCoordinator]):
    """An entity of a MOON device. `key` tells the device's entities apart."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MoonCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        status = coordinator.data["status"]
        # The serial number (or the address, see config_flow.py) that the device was set up with.
        device_id = entry.unique_id
        self._attr_unique_id = f"{device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            manufacturer=MANUFACTURER,
            model=status.get("model"),
            name=entry.title,  # the name chosen at setup
            serial_number=status.get("serial_num"),
            sw_version=status.get("version"),
            configuration_url=f"http://{entry.data[CONF_HOST]}:50003/adc-monitor.html",
        )

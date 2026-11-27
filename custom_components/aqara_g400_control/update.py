"""Firmware notification only."""
from homeassistant.components.update import UpdateDeviceClass, UpdateEntity, UpdateEntityFeature
from homeassistant.const import EntityCategory
from .entity import G400Entity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Firmware(entry.runtime_data)])


class Firmware(G400Entity, UpdateEntity):
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_entity_category = EntityCategory.CONFIG
    _attr_supported_features = UpdateEntityFeature(0)
    _attr_title = "Aqara G400 firmware"

    def __init__(self, coordinator):
        super().__init__(coordinator, "firmware")

    @property
    def installed_version(self):
        return self.coordinator.data.get("installed")

    @property
    def latest_version(self):
        return self.coordinator.data.get("latest")

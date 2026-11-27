"""Optional read-only settings; no independent polling."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory
from .api import Period
from .entity import G400Entity
from .model import firmware_available


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities([FirmwareAvailable(c), *[Setting(c, key)
                        for key in ("dnd", "tamper", "rtsp")]])


class Setting(G400Entity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self.key = key

    @property
    def is_on(self):
        value = self.coordinator.data["optional"].get(self.key)
        if self.key == "dnd":
            try:
                return Period.decode(int(value)).enabled
            except (TypeError, ValueError):
                return None
        return {"0": False, "1": True}.get(str(value))


class FirmwareAvailable(G400Entity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:update"

    def __init__(self, coordinator):
        super().__init__(coordinator, "firmware_available")

    @property
    def is_on(self):
        data = self.coordinator.data
        return firmware_available(data.get("installed"), data.get("latest"))

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {"installed_version": data.get("installed"),
                "latest_version": data.get("latest"),
                "last_successful_check": data.get("firmware_checked"),
                "check_error": data.get("firmware_error")}

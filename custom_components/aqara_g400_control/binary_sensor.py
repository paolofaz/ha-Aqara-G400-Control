"""Optional read-only settings; no independent polling."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory
from .api import Period
from .entity import G400Entity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Setting(entry.runtime_data, key)
                        for key in ("dnd", "tamper", "rtsp")])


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

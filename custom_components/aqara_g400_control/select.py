"""LED mode."""
from homeassistant.components.select import SelectEntity
from .entity import G400Entity
from .model import led_mode


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LEDMode(entry.runtime_data)])


class LEDMode(G400Entity, SelectEntity):
    _attr_options = ["auto", "on", "off", "custom"]
    _attr_icon = "mdi:led-on"

    def __init__(self, coordinator):
        super().__init__(coordinator, "led_mode")

    @property
    def available(self):
        return super().available and self.coordinator.data.get("led") is not None

    @property
    def current_option(self):
        data = self.coordinator.data
        return led_mode(data.get("led"), data["auto"], data.get("manual_app", False))

    async def async_select_option(self, option):
        await self.coordinator.async_set_mode(option)

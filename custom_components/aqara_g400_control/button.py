"""Manual operations; no reboot until verified on the G400."""
from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from .entity import G400Entity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SyncLED(entry.runtime_data), CheckFirmware(entry.runtime_data)])


class SyncLED(G400Entity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:sync"

    def __init__(self, coordinator):
        super().__init__(coordinator, "sync_led")

    async def async_press(self):
        await self.coordinator.async_sync()


class CheckFirmware(G400Entity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:update"

    def __init__(self, coordinator):
        super().__init__(coordinator, "check_firmware")

    async def async_press(self):
        await self.coordinator.async_check_firmware()

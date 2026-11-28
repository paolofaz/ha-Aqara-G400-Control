"""Manual operations, including local ONVIF reboot."""
from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.const import EntityCategory
from .entity import G400Entity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([SyncLED(entry.runtime_data), CheckFirmware(entry.runtime_data),
                        Restart(entry.runtime_data)])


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


class Restart(G400Entity, ButtonEntity):
    """Delegate a real device reboot to the explicitly selected ONVIF button."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, coordinator):
        super().__init__(coordinator, "restart")
        self._refresh_cancel = None
        self._in_progress = False

    @property
    def available(self):
        # A local reboot remains useful even when the Aqara cloud is down.
        return True

    async def async_will_remove_from_hass(self):
        if self._refresh_cancel:
            self._refresh_cancel()
            self._refresh_cancel = None
        await super().async_will_remove_from_hass()

    async def _refresh_after_reboot(self, _now):
        self._refresh_cancel = None
        await self.coordinator.async_refresh_after_reboot()

    async def async_press(self):
        if self._in_progress or self._refresh_cancel:
            raise HomeAssistantError("A reboot is already in progress; wait for the refresh")
        target = self.coordinator.entry.options.get("onvif_restart")
        if not target:
            raise HomeAssistantError("Select the G400 ONVIF reboot button in integration options first")
        registry = er.async_get(self.hass)
        entity_id = registry.async_get_entity_id("button", "onvif", target)
        state = self.hass.states.get(entity_id) if entity_id else None
        if (state is None or state.state == STATE_UNAVAILABLE
                or state.attributes.get("device_class") != ButtonDeviceClass.RESTART):
            raise HomeAssistantError("Configured ONVIF reboot button is unavailable or invalid")
        self._in_progress = True
        try:
            # One command only, with no retry on timeout or other failure.
            await self.hass.services.async_call(
                "button", "press", {"entity_id": entity_id}, blocking=True
            )
        finally:
            self._in_progress = False
            # Even an ambiguous timeout may have triggered a real reboot.
            self._refresh_cancel = async_call_later(
                self.hass, 60, self._refresh_after_reboot
            )

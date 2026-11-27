"""Shared device information."""
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN


class G400Entity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.did}_{key}"
        self._attr_translation_key = key

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self.coordinator.did)},
                          name=self.coordinator.entry.title, manufacturer="Aqara",
                          model="Video Doorbell G400",
                          sw_version=(self.coordinator.data or {}).get("installed"))

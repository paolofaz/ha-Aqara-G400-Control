"""Read-only diagnostic entities."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, SIGNAL_STRENGTH_DECIBELS_MILLIWATT
from homeassistant.util import dt as dt_util
from .api import Period
from .entity import G400Entity
from .model import REBOOT_REASONS, reboot_reason


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities([
        RSSI(c), Value(c, "reboot_count", "mdi:restart"),
        LEDTime(c, "led_start", True), LEDTime(c, "led_end", False),
        LastSync(c), RebootReason(c), FirmwareVersion(c),
        OptionalValue(c, "infrared"), OptionalValue(c, "rings"),
        OptionalValue(c, "ringtone"),
    ])


class Value(G400Entity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, key, icon, enabled=True):
        super().__init__(coordinator, key)
        self.key = key
        self._attr_icon = icon
        self._attr_entity_registry_enabled_default = enabled

    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)


class RSSI(Value):
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator):
        super().__init__(coordinator, "rssi", "mdi:wifi")


class LEDTime(G400Entity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator, key, start):
        super().__init__(coordinator, key)
        self.start = start

    @property
    def native_value(self):
        value = self.coordinator.data.get("led")
        if value is None:
            return None
        period = Period.decode(value)
        if not period.enabled:
            return None
        mins = period.start if self.start else period.end
        return f"{mins // 60:02d}:{mins % 60:02d}"


class LastSync(G400Entity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator):
        super().__init__(coordinator, "last_sync")

    @property
    def native_value(self):
        value = self.coordinator.data.get("last_sync")
        return dt_util.parse_datetime(value) if value else None


class OptionalValue(G400Entity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self.key = key
        if key == "infrared":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["off", "on", "auto"]

    @property
    def native_value(self):
        value = self.coordinator.data["optional"].get(self.key)
        if self.key == "infrared":
            return {"0": "off", "1": "on", "2": "auto"}.get(str(value))
        if self.key in ("rings", "ringtone"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
        return None


class RebootReason(G400Entity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*REBOOT_REASONS.values(), "unrecognized"]
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:information-outline"

    def __init__(self, coordinator):
        super().__init__(coordinator, "reboot_reason")

    @property
    def native_value(self):
        return reboot_reason(self.coordinator.data.get("reboot_reason"))

    @property
    def extra_state_attributes(self):
        return {"raw_code": self.coordinator.data.get("reboot_reason")}


class FirmwareVersion(Value):
    def __init__(self, coordinator):
        super().__init__(coordinator, "firmware_version", "mdi:chip")
        self.key = "installed"

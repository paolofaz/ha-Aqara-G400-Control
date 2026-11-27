"""Smoke test inside the official Home Assistant runtime."""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

package = "custom_components.aqara_g400_control"
for module in ("", "api", "const", "config_flow", "coordinator", "entity",
               "select", "sensor", "binary_sensor", "update", "button", "diagnostics"):
    importlib.import_module(package + ("." + module if module else ""))

from custom_components.aqara_g400_control.sensor import RSSI

sensor = RSSI(SimpleNamespace(did="test", data={"rssi": -45}))
assert sensor.native_value == -45
assert sensor.native_unit_of_measurement == "dBm"
print("All integration platform imports and RSSI unit check passed.")

from custom_components.aqara_g400_control.sensor import FirmwareVersion, RebootReason
from custom_components.aqara_g400_control.binary_sensor import FirmwareAvailable
from custom_components.aqara_g400_control.update import Firmware
from custom_components.aqara_g400_control.select import LEDMode

coordinator = SimpleNamespace(did="test", last_update_success=True, data={
    "installed": "4.5.20_0030", "latest": "4.5.20_0030",
    "led": 2878, "auto": False, "manual_app": True, "reboot_reason": "1",
})
assert FirmwareVersion(coordinator).native_value == "4.5.20_0030"
assert FirmwareAvailable(coordinator).is_on is False
assert Firmware(coordinator).state == "off"
assert RebootReason(coordinator).native_value == "power_on"
assert LEDMode(coordinator).current_option == "custom"
coordinator.data["latest"] = None
assert FirmwareAvailable(coordinator).is_on is None
assert FirmwareVersion(coordinator).native_value == "4.5.20_0030"
assert Firmware(coordinator).state is None
print("Firmware, reboot reason and manual mode smoke checks passed.")

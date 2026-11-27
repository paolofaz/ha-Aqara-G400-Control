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

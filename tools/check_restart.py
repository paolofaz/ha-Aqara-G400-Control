"""Exercise local reboot routing without hardware or network (inside HA container)."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from homeassistant.exceptions import HomeAssistantError
from custom_components.aqara_g400_control.button import Restart


async def main():
    coordinator = Mock()
    coordinator.did = "test"
    coordinator.entry.options = {}
    coordinator.async_refresh_after_reboot = AsyncMock()
    button = Restart(coordinator)
    button.hass = Mock()
    button.hass.services.async_call = AsyncMock()
    with patch("custom_components.aqara_g400_control.button.er.async_get") as registry, \
         patch("custom_components.aqara_g400_control.button.async_call_later") as later:
        try:
            await button.async_press()
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("Unconfigured reboot was accepted")
        coordinator.entry.options["onvif_restart"] = "selected_unique_id"
        registry.return_value.async_get_entity_id.return_value = "button.g400_reboot"
        button.hass.states.get.return_value = SimpleNamespace(
            state="unknown", attributes={"device_class": "restart"})
        await button.async_press()
        registry.return_value.async_get_entity_id.assert_called_once_with(
            "button", "onvif", "selected_unique_id")
        button.hass.services.async_call.assert_awaited_once_with(
            "button", "press", {"entity_id": "button.g400_reboot"}, blocking=True)
        assert later.call_args.args[1] == 60
        try:
            await button.async_press()
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("Duplicate reboot was accepted")
        await button._refresh_after_reboot(None)
        coordinator.async_refresh_after_reboot.assert_awaited_once()
        button.hass.states.get.return_value.state = "unavailable"
        try:
            await button.async_press()
        except HomeAssistantError:
            pass
        else:
            raise AssertionError("Unavailable target was accepted")
        assert button.hass.services.async_call.await_count == 1
    print("ONVIF restart checks passed")


asyncio.run(main())

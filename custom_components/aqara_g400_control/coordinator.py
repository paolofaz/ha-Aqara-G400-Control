"""Shared hourly batch, conservative writes and local astronomical schedule."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time

from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import AqaraError, AqaraAPIError, Period, LED_RID
from .const import (
    DOMAIN, RSSI_RID, REBOOT_RID, OPTIONAL, REBOOT_REASON_PATH,
    AUTH_CODES, LOGIN_AUTH_CODES,
)
from .model import parse_batch, firmware_latest, manual_value

_LOGGER = logging.getLogger(__name__)
IDS = [LED_RID, RSSI_RID, REBOOT_RID, *OPTIONAL.values()]


class G400Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, api):
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN,
                         update_interval=timedelta(hours=1))
        self.entry = entry
        self.api = api
        self.did = entry.data["did"]
        self.operation = asyncio.Lock()
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.state = {"auto": False, "expected": None, "pending": None,
                      "last_sync": None, "sync_key": None, "manual_app": False,
                      "installed_firmware": None}
        self._firmware_due = 0.0
        self._firmware = {"installed": entry.data.get("firmware"), "latest": None,
                          "firmware_error": None, "firmware_checked": None}
        self._failures = 0
        self._reason_count = None
        self._reason = None
        self._reason_due = 0.0

    async def _async_setup(self):
        stored = await self.store.async_load()
        if isinstance(stored, dict):
            self.state.update({k: stored[k] for k in self.state if k in stored})
        if self.state["installed_firmware"]:
            self._firmware["installed"] = self.state["installed_firmware"]

    async def _login(self):
        try:
            await self.api.login(self.entry.data["email"], self.entry.data["password"])
        except AqaraAPIError as err:
            if err.code in LOGIN_AUTH_CODES:
                raise ConfigEntryAuthFailed("Aqara authentication rejected") from err
            raise

    async def _read(self, method, *args):
        if not self.api.token:
            await self._login()
        try:
            return await method(*args)
        except AqaraAPIError as err:
            if err.code not in AUTH_CODES:
                raise
            self.api.token = None
            await self._login()
            return await method(*args)

    async def _save(self):
        await self.store.async_save(dict(self.state))

    async def _external_change(self, actual):
        if self.state["auto"]:
            pending = self.state["pending"]
            if pending is not None and actual == pending:
                self.state.update(expected=actual, pending=None)
                await self._save()
            elif actual != self.state["expected"]:
                self.state.update(auto=False, expected=None, pending=None, sync_key=None,
                                  manual_app=True)
                await self._save()
                _LOGGER.info("LED schedule changed externally; automatic mode paused")
            elif pending is not None:
                self.state["pending"] = None
                await self._save()

    def _sync_key(self):
        return [dt_util.now().date().isoformat(),
                self.entry.options.get("sunrise_offset", 0),
                self.entry.options.get("sunset_offset", 0),
                str(self.hass.config.latitude), str(self.hass.config.longitude),
                str(self.hass.config.time_zone)]

    def _astronomical(self):
        date = dt_util.now().date()
        times = []
        for event, key in (("sunrise", "sunrise_offset"), ("sunset", "sunset_offset")):
            utc = get_astral_event_date(self.hass, event, date)
            if utc is None:
                raise HomeAssistantError("Sunrise or sunset unavailable at this location")
            local = dt_util.as_local(utc + timedelta(minutes=self.entry.options.get(key, 0)))
            if local.date() != date:
                raise HomeAssistantError("Astronomical offset crosses midnight")
            times.append(local.hour * 60 + local.minute)
        if times[0] >= times[1]:
            raise HomeAssistantError("Invalid astronomical suppression period")
        return Period(*times, True).encode()

    async def _write_verified(self, old, target):
        if old == target:
            return old
        # A failed write is never repeated in the same operation.
        await self.api.write_led(self.did, target)
        await asyncio.sleep(5)
        actual = await self._read(self.api.read_led, self.did)
        if actual != target:
            raise AqaraError("LED readback does not match requested value")
        return actual

    async def _apply_auto(self, old):
        target = self._astronomical()
        self.state.update(auto=True, expected=old, pending=target, sync_key=None,
                          manual_app=False)
        await self._save()
        value = await self._write_verified(old, target)
        self.state.update(expected=value, pending=None, sync_key=self._sync_key(),
                          last_sync=dt_util.utcnow().isoformat())
        await self._save()
        return value

    async def _refresh_firmware(self):
        devices = await self._read(self.api.devices)
        device = next((x for x in devices if x["did"] == self.did), None)
        if not device:
            raise AqaraError("Configured G400 not found")
        installed = device.get("firmwareVersion")
        if isinstance(installed, str) and installed.strip():
            self._firmware["installed"] = installed
            if self.state["installed_firmware"] != installed:
                self.state["installed_firmware"] = installed
                await self._save()
        # Do not discard the known installed version when an optional field is absent.
        entries = await self._read(self.api.firmware, self.did)
        self._firmware["latest"] = firmware_latest(self._firmware["installed"], entries)
        self._firmware["firmware_checked"] = dt_util.utcnow().isoformat()
        self._firmware["firmware_error"] = (
            None if self._firmware["latest"] is not None else "ambiguous_firmware_response"
        )

    def _firmware_failed(self, err):
        # A failed OTA check is not equivalent to no update; keep installed version.
        self._firmware["latest"] = None
        self._firmware["firmware_error"] = str(err)
        _LOGGER.warning("Firmware check unavailable: %s", err)

    async def _refresh_reason(self, count):
        # A separate unverified trait, queried only at startup or when count changes.
        if count is None or count == self._reason_count or time.monotonic() < self._reason_due:
            return
        self._reason_due = time.monotonic() + 3600
        self._reason = None
        try:
            items = await self._read(self.api.traits, self.did, [REBOOT_REASON_PATH])
            value = next((x.get("value") for x in items
                          if x.get("path") == REBOOT_REASON_PATH), None)
            self._reason = str(value)[:100] if isinstance(value, (str, int)) else None
            self._reason_count = count
        except AqaraError as err:
            _LOGGER.debug("Optional reboot reason unavailable: %s", err)

    async def _async_update_data(self):
        async with self.operation:
            try:
                raw = await self._read(self.api.resources, self.did, IDS)
                data = parse_batch(raw)
            except AqaraError as err:
                self._failures += 1
                self.update_interval = timedelta(hours=min(12, 2 ** min(self._failures, 4)))
                raise UpdateFailed(str(err)) from err
            self._failures = 0
            self.update_interval = timedelta(hours=1)
            await self._external_change(data["led"])
            if self.state["auto"] and self.state["sync_key"] != self._sync_key():
                try:
                    data["led"] = await self._apply_auto(data["led"])
                except (AqaraError, HomeAssistantError) as err:
                    _LOGGER.warning("Automatic LED synchronization failed: %s", err)
                    data["led"] = None
            if time.monotonic() >= self._firmware_due:
                self._firmware_due = time.monotonic() + 12 * 3600
                try:
                    await self._refresh_firmware()
                except AqaraError as err:
                    self._firmware_failed(err)
            await self._refresh_reason(data["reboot_count"])
            return {**data, **self._firmware,
                    "optional": {key: raw.get(rid) for key, rid in OPTIONAL.items()},
                    "reboot_reason": self._reason if data["reboot_count"] == self._reason_count else None,
                    "auto": self.state["auto"], "manual_app": self.state["manual_app"],
                    "last_sync": self.state["last_sync"]}

    def _publish_led(self, value):
        self.async_set_updated_data({**self.data, "led": value,
                                     "auto": self.state["auto"],
                                     "manual_app": self.state["manual_app"],
                                     "last_sync": self.state["last_sync"]})

    async def async_set_mode(self, mode):
        async with self.operation:
            try:
                current = await self._read(self.api.read_led, self.did)
                if mode == "auto":
                    actual = await self._apply_auto(current)
                else:
                    target = manual_value(current, mode)
                    self.state.update(auto=False, expected=None, pending=None, sync_key=None,
                                      manual_app=(mode == "custom"))
                    await self._save()
                    actual = await self._write_verified(current, target)
            except (AqaraError, ConfigEntryAuthFailed, ValueError) as err:
                self._publish_led(None)
                raise HomeAssistantError(str(err)) from err
            self._publish_led(actual)

    async def async_sync(self):
        async with self.operation:
            if not self.state["auto"]:
                raise HomeAssistantError("Select automatic LED mode first")
            try:
                current = await self._read(self.api.read_led, self.did)
                await self._external_change(current)
                if not self.state["auto"]:
                    self._publish_led(current)
                    raise HomeAssistantError("Schedule changed externally; select automatic again")
                value = await self._apply_auto(current)
            except (AqaraError, ConfigEntryAuthFailed) as err:
                self._publish_led(None)
                raise HomeAssistantError(str(err)) from err
            self._publish_led(value)

    async def async_check_firmware(self):
        async with self.operation:
            self._firmware_due = time.monotonic() + 12 * 3600
            try:
                await self._refresh_firmware()
            except (AqaraError, ConfigEntryAuthFailed) as err:
                self._firmware_failed(err)
                self.async_set_updated_data({**self.data, **self._firmware})
                raise HomeAssistantError(str(err)) from err
            self.async_set_updated_data({**self.data, **self._firmware})

    async def async_refresh_after_reboot(self):
        """Refresh real cloud diagnostics after a manually requested local reboot."""
        self._reason_due = 0.0
        await self.async_request_refresh()

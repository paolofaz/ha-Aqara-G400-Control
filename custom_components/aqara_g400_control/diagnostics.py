"""Allowlisted diagnostic output, no credentials or device identifiers."""


async def async_get_config_entry_diagnostics(hass, entry):
    c = entry.runtime_data
    data = c.data or {}
    return {"model": "G400", "region": "EU",
            "state": {key: data.get(key) for key in (
                "led", "rssi", "reboot_count", "installed", "latest",
                "auto", "manual_app", "last_sync", "optional", "firmware_error",
                "firmware_checked", "reboot_reason")},
            "offsets": {key: entry.options.get(key, 0)
                        for key in ("sunrise_offset", "sunset_offset")}}

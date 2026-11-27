# Aqara G400 Control

Experimental Home Assistant custom integration for the Aqara G400 wired video doorbell, using the unofficial European Aqara cloud API. Native Apple Home / HomeKit Secure Video and ONVIF remain unchanged. No additional hub, push subscriptions or doorbell-event polling.

**Version 0.1.0-beta.1 — development preview.** API read/write and restoration of the LED schedule were verified on a European G400 running 4.5.20_0030; the Home Assistant integration still requires installation testing. Do not rely on this integration for security-critical operation.

## Installation

Home Assistant 2026.3 or newer. For a prerelease, enable beta versions if using HACS. Add this repository as a custom Integration repository in HACS, then select the prerelease if available. Alternatively copy the complete `custom_components/aqara_g400_control` directory from the `sviluppo` branch to `<HA config>/custom_components/`, restart Home Assistant, then add **Aqara G400 Control** under Settings → Devices & services.

Use the email and password of your European Aqara Home account. Passwords are stored in Home Assistant's config-entry storage, not in this repository; protect your HA backups and configuration. No token, password or device identifier is included in diagnostic downloads.

## Entities

| Entity | Default | Operation |
|---|---|---|
| LED mode | Enabled | Automatic / Always allowed / Always suppressed / Existing schedule |
| LED suppression starts/ends | Enabled | Native programmed time |
| Last LED synchronization | Enabled | Local timestamp |
| Wi-Fi signal | Enabled | dBm, cloud-reported |
| Reboot count | Enabled | Cloud-reported count |
| Firmware | Enabled | Read-only update offer, installation via Aqara Home |
| Synchronize LED schedule | Enabled | On demand |
| Check firmware updates | Enabled | On demand |
| Last reboot reason (raw) | Disabled | Experimental, queried at startup or when reboot count changes |
| Night vision, number of rings, outdoor ringtone | Disabled | Read-only |
| DND schedule enabled, tamper alarm enabled, RTSP enabled | Disabled | Read-only |

Enable optional entities in HA's entity settings. Their values may be unknown if the cloud does not return them. DND reports whether the schedule is enabled, not whether DND is currently active.

## LED mode

First setup is read-only. Choose **Automatic** explicitly to enable sunrise/sunset scheduling. Every day, on the first successful hourly update, the integration calculates the current local day's sunrise and sunset using Home Assistant's configured location/timezone and programs the G400's native LED suppression window. Offsets can be configured from −120 to +120 minutes. An offset that crosses midnight or an unavailable astronomical event is not written. Changing options causes a reload and resynchronization in automatic mode.

Always allowed disables the suppression schedule (Apple Home can still control the indicator). Always suppressed uses 00:00–23:59, the tested native setting; behaviour in the last minute has not been verified. Existing schedule leaves the current G400 setting untouched and stops automation. It does not restore an earlier custom schedule. Manual modes suspend astronomical scheduling. External changes detected during polling pause automatic mode.

The physical LED and its colour are not directly measured. Persistence across a G400 restart or internet outage remains unverified.

## Cloud traffic

One batched read every 60 minutes for LED, RSSI, reboot count and optional settings. Two firmware-related reads every 12 hours (device metadata and update offer). Reboot reason is checked at startup and when reboot count changes; an unsuccessful optional query is retried no more often than hourly. Authentication is reused within the session. A changed LED schedule is written and verified by readback, not rewritten if already identical. Primary read failures cause progressive backoff.

## Known limitations

- G400 remote reboot is not included: the G3 command has not been independently verified for G400. No factory reset or speculative write.
- Optional settings are intentionally read-only until write tests have been completed.
- The firmware endpoint returned an empty offer list on the tested device. A real update offer is not yet verified.
- No ring event, volume, video streaming, privacy or recording controls. Keep the existing Apple Home and ONVIF setup.
- EU only; undocumented APIs may change without notice. Cloud data may be stale.

## Development

See [DEVELOPMENT.md](DEVELOPMENT.md) for protocol references and real-device discovery. Run:

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
python -m compileall -q custom_components tools tests
```

Not affiliated with Aqara or Home Assistant. Original schematic brand icons included.

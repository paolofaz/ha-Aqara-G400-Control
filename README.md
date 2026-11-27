# Aqara G400 Control

Experimental Home Assistant integration for the Aqara G400 wired video doorbell, using the unofficial European Aqara cloud API. Native Apple Home / HomeKit Secure Video and ONVIF remain unchanged. No additional hub, push subscriptions or doorbell-event polling.

**Version 0.1.0-beta.3.** LED read/write/restore, Home Assistant installation, manual LED modes and astronomical synchronization were verified on a European G400 running firmware 4.5.20_0030 and Home Assistant 2026.11.3 (beta.2). The changes in beta.3 require real-device confirmation. Do not rely on this integration for security-critical operation.

## Installation

Home Assistant 2026.3 or newer. Add this repository as a custom Integration repository in HACS, enable beta versions if needed, select the latest prerelease, install and restart Home Assistant. Add **Aqara G400 Control** in Settings → Devices & services.

Use the email and password of your European Aqara Home account. Home Assistant stores config-entry credentials in its configuration storage; they are not encrypted by this integration. Protect access to the config directory and backups. If your device is accessible through a separate Aqara account with a shared home, prefer that account after verifying that it can read and write the LED setting. Shared-account permissions have not yet been tested. The private login returns a session token, but no verified refresh-token workflow is known. The session is reused while the integration is running; credentials are required for initial login and reauthentication. Do not share diagnostic logs containing credentials; diagnostic exports are allowlisted.

## Entities

| Entity | Default | Operation |
|---|---|---|
| LED mode | Enabled | Automatic / Always allowed / Always suppressed / Manual from Aqara app |
| LED suppression starts/ends | Enabled | Native programmed time |
| Last LED synchronization | Enabled | Local timestamp |
| Wi-Fi signal | Enabled | dBm, cloud-reported |
| Reboot count | Enabled | Cloud-reported count |
| Installed firmware version | Enabled | Last known version reported by Aqara |
| Firmware update available | Enabled | Binary sensor; unknown if check failed or ambiguous |
| Firmware | Enabled | Native HA update entity, notification only |
| Synchronize LED schedule | Enabled | On demand |
| Check firmware updates | Enabled | On demand |
| Last reboot reason | Disabled | Decoded per Aqara General Diagnostics; raw code in attributes |
| Night vision, number of rings, outdoor ringtone | Disabled | Read-only |
| DND schedule enabled, tamper alarm enabled, RTSP enabled | Disabled | Read-only |

Enable optional entities in HA entity settings. Their values may be unknown if the cloud does not return them. DND reports whether the schedule is enabled, not whether DND is currently active.

## LED mode

First setup is read-only. Choose **Automatic** explicitly to enable sunrise/sunset scheduling. Every day, on the first successful hourly update, the integration calculates the current local day's sunrise and sunset using Home Assistant's location/timezone and programs the G400's native LED suppression window. Offsets can be configured from −120 to +120 minutes. An offset crossing midnight or unavailable astronomical event is not written. Changing options causes a reload and resynchronization in automatic mode.

Always allowed disables the suppression schedule (Apple Home can still control the indicator). Always suppressed uses 00:00–23:59, the tested native setting; behaviour in the last minute has not been verified. Manual from Aqara app leaves the current G400 setting untouched, stops astronomical scheduling and retains the selected manual mode. It does not restore an earlier custom schedule. External changes detected during polling pause automatic mode.

The physical LED and its colour are not directly measured. Persistence across a G400 restart or internet outage remains unverified.

## Firmware and diagnostics

Installed version is shown separately from update availability. An empty successful firmware-offer response means no update is currently offered to the device; failed or ambiguous responses remain unknown. The last successful check and sanitized check error are exposed on the update-availability binary sensor. Firmware installation remains in Aqara Home.

Reboot reason follows the official [Aqara Data Model Tags, General Diagnostics / RebootReasonEnum8](https://docs.aqara.com/docs/aqara-developer/aqara-data-model-specification/aqara-data-model-tags/). Unknown codes retain their raw value. This mapping is documented by Aqara but has not been exhaustively tested against the G400.

## Cloud traffic

One batched read every 60 minutes for LED, RSSI, reboot count and optional settings. Two firmware-related reads every 12 hours (device metadata and update offer). Reboot reason is checked at startup and when reboot count changes; an unsuccessful optional query is retried no more often than hourly. Authentication is reused within the session. A changed LED schedule is written and verified by readback, not rewritten if already identical. Primary read failures cause progressive backoff.

## Known limitations

- G400 remote reboot is not included: the G3 command has not been independently verified for G400. No factory reset or speculative write.
- Optional settings remain read-only until write tests have been completed.
- The firmware endpoint returned an empty offer list on the tested device. A real update offer is not yet verified.
- No ring event, volume, video streaming, privacy or recording controls. Keep the existing Apple Home and ONVIF setup.
- EU only; other regions and shared accounts are not tested. Undocumented APIs may change without notice. Cloud data may be stale.
- Aqara may throttle requests, reject logins or restrict accounts accessing its unofficial API. No published limits are known; avoid frequent manual refreshes or repeated logins.

## Development

See [DEVELOPMENT.md](DEVELOPMENT.md) for protocol references and real-device discovery. Tests:

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
python -m compileall -q custom_components tools tests
```

CI also checks integration imports inside the official Home Assistant 2026.11.3 container. Not affiliated with Aqara or Home Assistant. Original schematic brand icons included.

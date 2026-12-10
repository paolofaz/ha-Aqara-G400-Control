# Aqara G400 Control

Home Assistant custom integration for the Aqara G400 wired video doorbell, using the unofficial European Aqara cloud API. Native Apple Home / HomeKit Secure Video and ONVIF remain unchanged. No additional hub, push subscriptions or doorbell-event polling.

**Version 1.0.1 — local ONVIF reboot.** The new restart button delegates to an explicitly selected ONVIF reboot entity. The 1.0.0 LED and diagnostics implementation remains unchanged. The new reboot path has not yet been tested on the maintainer's physical device.

**Version 1.0.0 — first stable release.** Tested on a European Aqara G400 running firmware `4.5.20_0030` and Home Assistant `2026.11.3`. The LED changes were physically confirmed, and astronomical schedule, firmware version, no-update state, RSSI, reboot count and translated reboot reason were verified in Home Assistant. This release promotes the tested beta.3 code without functional changes. Do not rely on this integration for security-critical operation.

## Installation

Requires Home Assistant 2026.3 or newer (tested on 2026.11.3), a European Aqara Home account and a G400 already configured in Aqara Home.

### Home Assistant 2026.11 and newer: Marketplace

1. Open **Settings → Marketplace**, select **Add from link**, and enter `https://github.com/paolofaz/ha-Aqara-G400-Control`. If prompted, connect GitHub to add the custom repository.
2. Open **Aqara G400 Control**, select **Install**, and follow the setup flow.

### Home Assistant 2026.3–2026.10: HACS

1. In HACS, open the three-dot menu → Custom repositories.
2. Add `https://github.com/paolofaz/ha-Aqara-G400-Control` as an **Integration**.
3. Find **Aqara G400 Control**, download the latest stable version and restart Home Assistant.
4. Open Settings → Devices & services → Add integration → **Aqara G400 Control**.

In either setup flow, sign in, then select **Automatic** if you want sunset/sunrise control. No settings are written during initial setup.

Existing beta users can update through Marketplace or HACS, depending on their Home Assistant version, without recreating the integration. No YAML or manual file copying is required.

Use the email and password of your European Aqara Home account. Home Assistant stores config-entry credentials in its configuration storage; they are not encrypted by this integration. Protect access to the config directory and backups. If your device is accessible through a separate Aqara account with a shared home, prefer that account after verifying that it can read and write the LED setting. Shared-account permissions have not yet been tested. The private login returns a session token, but no verified refresh-token workflow is known. The session is reused while the integration is running; credentials are required for initial login and reauthentication. Do not share diagnostic logs containing credentials; diagnostic exports are allowlisted.

## Why this integration?

The G400 indicator can remain red continuously when native Apple Home / HomeKit Secure Video is in use. This integration programs the camera's own LED suppression window from Home Assistant's sunrise and sunset times so the indicator can be suppressed during daylight and allowed at night. It does not proxy the video, replace Apple Home or change the pairing. Doorbell press events can remain in Apple Home and video in ONVIF/RTSP.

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
| Restart device | Enabled | Local ONVIF reboot; configure target once |
| Last reboot reason | Disabled | Decoded per Aqara General Diagnostics; raw code in attributes |
| Night vision, number of rings, outdoor ringtone | Disabled | Read-only |
| DND schedule enabled, tamper alarm enabled, RTSP enabled | Disabled | Read-only |

Enable optional entities in HA entity settings. Their values may be unknown if the cloud does not return them. DND reports whether the schedule is enabled, not whether DND is currently active.

## LED mode

First setup is read-only. Choose **Automatic** explicitly to enable sunrise/sunset scheduling. Every day, on the first successful hourly update, the integration calculates the current local day's sunrise and sunset using Home Assistant's location/timezone and programs the G400's native LED suppression window. Offsets can be configured from −120 to +120 minutes. An offset crossing midnight or unavailable astronomical event is not written. Changing options causes a reload and resynchronization in automatic mode.

Always allowed disables the suppression schedule (Apple Home can still control the indicator). Always suppressed uses 00:00–23:59, the tested native setting; behaviour in the last minute has not been verified. Manual from Aqara app leaves the current G400 setting untouched, stops astronomical scheduling and retains the selected manual mode. It does not restore an earlier custom schedule. External changes detected during polling pause automatic mode.

The physical LED and its colour are not directly measured. Persistence across a G400 restart or internet outage remains unverified.

## Restart device (1.0.1)

Enable RTSP/ONVIF in Aqara Home and add the G400 to Home Assistant's built-in ONVIF integration if not already present. Open Aqara G400 Control → Configure, select the ONVIF **Reboot** button belonging to this exact G400, and save. No credentials are copied and existing LED options are preserved. The new native **Restart device** button sends one local command via Home Assistant; it can also be used in automations. It does not factory-reset the doorbell or change pairing. Video and doorbell availability may be interrupted during reboot. A cloud diagnostic refresh is requested after 60 seconds; cloud-reported reboot count and reason may take longer to update. No automatic reboot retry is performed. Without a selected ONVIF button, pressing Restart displays a configuration error. Other functions do not require ONVIF.

## Firmware and diagnostics

Installed version is shown separately from update availability. An empty successful firmware-offer response means no update is currently offered to the device; failed or ambiguous responses remain unknown. The last successful check and sanitized check error are exposed on the update-availability binary sensor. Firmware installation remains in Aqara Home.

Reboot reason follows the official [Aqara Data Model Tags, General Diagnostics / RebootReasonEnum8](https://docs.aqara.com/docs/aqara-developer/aqara-data-model-specification/aqara-data-model-tags/). Unknown codes retain their raw value. This mapping is documented by Aqara but has not been exhaustively tested against the G400.

## Cloud traffic

One batched read every 60 minutes for LED, RSSI, reboot count and optional settings. Two firmware-related reads every 12 hours (device metadata and update offer): approximately 28 scheduled reads per day, excluding startup, authentication, occasional reboot-reason queries, manual requests, writes and verification. Reboot reason is checked at startup and when reboot count changes; an unsuccessful optional query is retried no more often than hourly. Authentication is reused within the session. A changed LED schedule is written and verified by readback, not rewritten if already identical. Primary read failures cause progressive backoff.

## Known limitations

- Reboot requires a configured local ONVIF reboot entity. The Aqara cloud reboot command remains unverified and is not used. No factory reset or speculative write. Real-device verification of the new integration button remains pending.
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

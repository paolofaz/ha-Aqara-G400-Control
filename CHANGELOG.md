# Changelog

## 0.1.0-beta.3

- Rename Existing schedule to Manual from Aqara app; persist selection and avoid any write when selected.
- Decode last reboot reason according to Aqara's official data model; keep raw code as attribute.
- Add installed firmware version and firmware update availability sensors; preserve last known installed version and expose sanitized OTA check errors.
- Document beta.2 hardware confirmation, credential storage, shared-account caveat and possible cloud limits.
- Maintain EU-only scope and verified LED writes; no polling interval change.

## 0.1.0-beta.2

- Fix RSSI sensor import on Home Assistant 2026.11.3: use the native SIGNAL_STRENGTH_DECIBELS_MILLIWATT constant.
- Validate imports of all integration platforms against Home Assistant 2026.11.3 before publishing.
- No change to device settings, cloud polling or existing config entries.

## 0.1.0-beta.1

First experimental Home Assistant preview.
- Verified native LED schedule read/write, automatic sunrise/sunset scheduling, manual modes, offsets and readback.
- One hourly resource batch for LED, Wi-Fi signal, reboot count and optional diagnostics.
- Read-only firmware update notification, checked every 12 hours.
- Optional reboot reason, night vision, rings, ringtone, DND schedule, tamper and RTSP diagnostics.
- Italian and English translations, local brand icons, HACS metadata.
- No reboot command or unverified configuration writes. Home Assistant installation test pending.

# Changelog

## 1.0.1 — 2026-11-28

- Add a native Restart device button using the existing local ONVIF integration, with explicit target selection in options.
- Keep LED control, firmware monitoring and hourly polling unchanged; request diagnostic refresh 60 seconds after reboot.
- No factory reset, automatic reboot retries or unverified Aqara cloud commands. Requires ONVIF setup; real-device verification pending.
- Update Italian and English translations and stable HACS release metadata.

## 1.0.0 — 2026-11-27

First stable release, promoting the verified beta.3 implementation without functional changes.

- Native G400 LED control, automatic sunrise/sunset schedule with offsets and manual modes.
- Hourly batched diagnostics: Wi-Fi RSSI, reboot count and optional settings.
- Human-readable reboot reason, installed firmware version and read-only update availability.
- Italian and English translations, custom brand icons, HACS installation and upgrade path.
- Verified in Home Assistant 2026.11.3 on EU G400 firmware 4.5.20_0030. Remaining hardware edge cases and unofficial API limitations are documented in the README.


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

# Development (sviluppo)

Not yet installable in Home Assistant. First milestone: validate read-only discovery on real hardware. No secrets, IDs, logs or credentials should be committed.

Confirmed on EU G400, firmware 4.5.20_0030: login, discovery, LED resource 14.21.85 read/write/restore. Always-off schedule tested 00:00–23:59; last-minute behaviour and interaction with Apple Home not independently established.

## Test

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
python -m unittest discover -s tests
python tools/discover.py
```

Discovery is one-shot: login, device list, batch resources, batch traits (no subscription requested), firmware query. No writes or firmware downloads. Only share the sanitized output.

## Agreed scope

- LED modes automatic / allowed / suppressed; offsets, daily astronomical schedule with local timezone; verify each write.
- Hourly batched reads; firmware query every 12 hours. No independent entity polling. Reuse session; backoff on failures; no repeated writes. Keep mode persistent across HA restarts. Do not silently override manual edits.
- RSSI and reboot count only if supported. Firmware availability read-only. Manual refresh and sync. Restart button only once G400 command is independently verified (no speculative reset commands).
- Optional controls only if verified useful; no outside volume, no reboot reason. No HomeKit / ONVIF changes, event polling, push, privacy, reset, firmware installation.
- EU only until other regions are tested.
- Icon in custom_components/aqara_g400_control/brand/ (original schematic, PNG 256/512).

## Protocol references

- https://github.com/absent42/Aqara-LANLink (G400 model catalogue, cloud client, packed period format)
- https://github.com/absent42/Aqara-Firmware-Query (firmware query)
- https://github.com/sdavides/AqaraPOST-Homeassistant (G3 reboot candidate, NOT verified for G400)

Private APIs can change or fail; no published rate limit. Do not use for critical security functions.

## Hardware discovery results

On European G400 firmware 4.5.20_0030, the LED resource read/write/restore is confirmed. RSSI (-45 dBm) and reported reboot count (6) return values through the trait read endpoint. The direct resource IDs returned by the trait metadata are 8.0.2026 and 8.0.2002, respectively; test these in the same batch as the LED before switching to a single hourly request. RTSP enabled returns 1; camera active, firmware trait and hardware trait return null. OTA query returns an empty list (no offered update). Volume, night vision, DND and tamper settings are readable but outside the first release. Remote reboot is unverified and must not be sent speculatively.

## Preview 0.1.0-beta.1

Direct batch read confirmed: LED 5162641, RSSI -45 dBm, reboot count 6. Added HA config flow, coordinator, read-only firmware entity, explicit automatic mode, optional read-only settings, experimental raw reboot reason and translations. HA runtime tests remain pending; release is a prerelease, not a production-ready version. No remote reboot or non-LED writes until independently validated.

## Beta.3 review

Beta.2 installation and LED modes confirmed in HA 2026.11.3; astronomical values 07:37–16:48 were displayed and manual LED changes physically verified. Reboot reason returned code 1, now decoded according to official Aqara model specification (0x8149). Firmware update entity unavailable on live HA; root cause not yet confirmed. Beta.3 separates installed version and availability, retains known metadata and exposes check errors. Initial 10 reachable commits reviewed for common credential and private-device identifier patterns across all distinct text versions, with no matches; public mobile signing parameters are not user credentials. Other regions, shared-account permissions, physical schedule persistence, full-day edge cases and remote reboot remain untested.

## Stable 1.0.0 — 2026-11-27

Beta.3 hardware screenshot confirms Automatic mode, programmed sunrise/sunset, last LED sync, firmware 4.5.20_0030, no offered update, reboot reason code 1 translated as power-on, reboot count 6, RSSI -45 dBm and optional diagnostics disabled. Promote the same implementation to 1.0.0 with release metadata and documentation only. Physical transition at programmed times, persistence through power loss and internet outage, last minute of full-day suppression and a positive OTA offer remain unverified. No remote reboot or speculative writes.

## Stable 1.0.1 — 2026-11-28

Add a native restart button delegating to the explicitly selected Home Assistant ONVIF restart entity (SystemReboot). The G400 exposes this entity as documented in [G400 ONVIF overview](https://indomus.it/componenti/lumi-aqara-videocitofono-g400/). No guessed cloud command is used. Physical verification of this new integration path is pending. A single delayed diagnostic refresh follows each attempt; no automatic retry.

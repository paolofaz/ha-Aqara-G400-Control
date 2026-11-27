"""One-shot discovery; never writes to the G400 or prints credentials."""
import asyncio
import getpass
import json
import sys
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.aqara_g400_control.api import AqaraClient, AqaraError, Period, LED_RID

RESOURCES = {
    LED_RID: "LED suppression period",
    "14.92.85": "Do not disturb period",
    "14.73.85": "Infrared mode",
    "14.47.85": "Number of rings",
    "14.8.85": "Outdoor ringtone",
    "1.10.85": "Doorbell press volume (unit unverified)",
    "14.11.85": "Device volume (unit unverified)",
    "4.66.85": "Tamper alarm",
}
TRAITS = {
    "1.171.20119": "Wi-Fi RSSI",
    "1.176.33096": "Reboot count",
    "7.136.20369": "RTSP enabled",
    "7.136.32930": "Camera active",
    "0.128.32896": "Firmware version",
    "0.128.32902": "Hardware version",
}


async def main():
    email = input("Aqara email: ").strip()
    password = getpass.getpass("Aqara password: ")
    async with aiohttp.ClientSession() as session:
        api = AqaraClient(session)
        await api.login(email, password)
        del password
        print("Login OK")
        devices = await api.devices()
        print(f"G400 found: {len(devices)}")
        for index, device in enumerate(devices, 1):
            did = device["did"]
            print(f"\nG400 #{index}")
            print("Installed firmware:", device.get("firmwareVersion"))
            report = {}
            try:
                values = await api.resources(did, list(RESOURCES))
                report["resources"] = {
                    rid: {"name": name, "value": values.get(rid)}
                    for rid, name in RESOURCES.items()
                }
                if LED_RID in values:
                    report["led_period"] = Period.decode(int(values[LED_RID])).as_dict()
            except (AqaraError, TypeError, ValueError) as err:
                report["resources_error"] = str(err)
            await asyncio.sleep(2)
            try:
                traits = await api.traits(did, list(TRAITS))
                by_path = {item["path"]: item for item in traits}
                report["traits"] = {
                    path: {
                        "name": label, "returned": path in by_path,
                        "value": by_path.get(path, {}).get("value"),
                        "traitTime": by_path.get(path, {}).get("traitTime"),
                        "propertyId": by_path.get(path, {}).get("propertyId"),
                        "unit": by_path.get(path, {}).get("unit"),
                    } for path, label in TRAITS.items()
                }
            except AqaraError as err:
                report["traits_error"] = str(err)
            await asyncio.sleep(2)
            try:
                entries = await api.firmware(did)
                report["firmware"] = []
                for item in entries:
                    upgrade = item.get("upgradeFirmware") or {}
                    if not isinstance(upgrade, dict):
                        upgrade = {}
                    report["firmware"].append({
                        "type": item.get("firmwareType"),
                        "installed": item.get("firmwareVersion"),
                        "offered": upgrade.get("firmwareVersion"),
                        "download_available": bool(upgrade.get("downloadUrl")),
                        "release_date": upgrade.get("releaseDate"),
                    })
            except AqaraError as err:
                report["firmware_error"] = str(err)
            print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except AqaraError as err:
        sys.exit(str(err))

"""Read the three candidate hourly resources in one batch; no writes."""
import asyncio
import getpass
import json
import sys
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.aqara_g400_control.api import AqaraClient, AqaraError, LED_RID

IDS = [LED_RID, "8.0.2026", "8.0.2002"]


async def main():
    async with aiohttp.ClientSession() as session:
        client = AqaraClient(session)
        await client.login(input("Aqara email: ").strip(),
                           getpass.getpass("Aqara password: "))
        devices = await client.devices()
        for index, device in enumerate(devices, 1):
            values = await client.resources(device["did"], IDS)
            print(f"G400 #{index}")
            print(json.dumps({rid: values.get(rid) for rid in IDS}, indent=2))
        if not devices:
            print("No G400 found")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except AqaraError as err:
        sys.exit(str(err))

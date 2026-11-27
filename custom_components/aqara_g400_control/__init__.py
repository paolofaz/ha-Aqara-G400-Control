"""Aqara G400 Control."""

async def async_setup_entry(hass, entry):
    # Lazy imports keep the standalone discovery tools usable without HA.
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .api import AqaraClient
    from .const import PLATFORMS
    from .coordinator import G400Coordinator

    api = AqaraClient(async_get_clientsession(hass), entry.data["phone_id"])
    coordinator = G400Coordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    from .const import PLATFORMS

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

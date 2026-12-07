"""The ProbeGlass integration: your homelab monitor's sensors in Home Assistant."""

from __future__ import annotations

from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ProbeGlassClient
from .const import DOMAIN
from .coordinator import ProbeGlassConfigEntry, ProbeGlassCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ProbeGlassConfigEntry) -> bool:
    """Set up ProbeGlass from a config entry."""
    verify_ssl = entry.data.get(CONF_VERIFY_SSL, True)
    client = ProbeGlassClient(
        async_get_clientsession(hass, verify_ssl=verify_ssl),
        entry.data[CONF_URL],
        entry.data[CONF_API_KEY],
        verify_ssl,
    )
    coordinator = ProbeGlassCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ProbeGlassConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ProbeGlassConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow removing a sensor's device once ProbeGlass no longer has the sensor."""
    sensors = entry.runtime_data.data.sensors if entry.runtime_data.data else {}
    for domain, identifier in device.identifiers:
        if domain != DOMAIN:
            continue
        if identifier == entry.entry_id:
            return False  # the installation itself stays
        sensor_id = identifier.rsplit("_", 1)[-1]
        if sensor_id.isdigit() and int(sensor_id) in sensors:
            return False
    return True

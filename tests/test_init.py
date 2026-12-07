"""Tests for setup and the entities."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from custom_components.probeglass.const import DOMAIN

from .conftest import URL, VERSION


async def test_setup_creates_entities(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.LOADED

    assert hass.states.get("binary_sensor.dns_over_tls_reachable").state == "on"
    assert hass.states.get("binary_sensor.nas_ssh_reachable").state == "off"
    assert hass.states.get("binary_sensor.printer_reachable").state == "unknown"

    status = hass.states.get("sensor.nas_ssh_status")
    assert status.state == "down"
    assert status.attributes["message"] == "connection refused"
    assert status.attributes["fail_streak"] == 5
    assert "target" not in status.attributes

    assert hass.states.get("sensor.dns_over_tls_latency").state == "55.46"
    # A paused sensor has no latency to report, rather than a fake zero.
    assert hass.states.get("sensor.printer_latency").state == "unavailable"
    assert hass.states.get("sensor.nas_ssh_uptime_24h").state == "91.5"

    problem = hass.states.get("binary_sensor.probeglass_problem")
    assert problem.state == "on"
    assert problem.attributes["down_sensors"] == ["NAS SSH"]
    assert hass.states.get("sensor.probeglass_sensors_down").state == "1"

    devices = dr.async_get(hass)
    hub = devices.async_get_device(identifiers={(DOMAIN, mock_entry.entry_id)})
    assert hub.sw_version == "0.5.0"
    nas = devices.async_get_device(identifiers={(DOMAIN, f"{mock_entry.entry_id}_3")})
    assert nas.via_device_id == hub.id

    assert await hass.config_entries.async_unload(mock_entry.entry_id)


async def test_refused_key_starts_reauth(hass: HomeAssistant, aioclient_mock, mock_entry) -> None:
    aioclient_mock.get(f"{URL}/api/version", json=VERSION)
    aioclient_mock.get(f"{URL}/api/summary", status=401)
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]


async def test_unreachable_retries(hass: HomeAssistant, aioclient_mock, mock_entry) -> None:
    aioclient_mock.get(f"{URL}/api/version", status=502)
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY

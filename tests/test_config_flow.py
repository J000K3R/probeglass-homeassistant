"""Tests for the config flow."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.probeglass.const import DOMAIN

from .conftest import KEY, SUMMARY, URL, VERSION

INPUT = {CONF_URL: "probeglass.test:8080/", CONF_API_KEY: f" {KEY} ", CONF_VERIFY_SSL: True}


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_api) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "probeglass.test"
    assert result["data"] == {CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}
    assert result["result"].unique_id == URL
    # The key travels as a header, never in the address.
    _method, _url, _data, headers = mock_api.mock_calls[-1]
    assert headers["X-API-Key"] == KEY


async def test_user_flow_refused_key(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{URL}/api/version", json=VERSION)
    aioclient_mock.get(f"{URL}/api/summary", status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_not_probeglass(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{URL}/api/version", text="<html>router</html>")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_already_configured(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_takes_a_new_key(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    result = await mock_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_API_KEY: "pgr_newkey"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_entry.data[CONF_API_KEY] == "pgr_newkey"


async def test_reconfigure_changes_address(hass: HomeAssistant, aioclient_mock, mock_entry) -> None:
    new = "http://10.0.0.5:8080"
    aioclient_mock.get(f"{new}/api/version", json=VERSION)
    aioclient_mock.get(f"{new}/api/summary", json=SUMMARY)
    mock_entry.add_to_hass(hass)
    result = await mock_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: new, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}
    )
    assert result["reason"] == "reconfigure_successful"
    assert mock_entry.data[CONF_URL] == new
    assert mock_entry.unique_id == new

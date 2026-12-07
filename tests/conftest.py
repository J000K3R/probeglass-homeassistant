"""Shared fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.probeglass.const import DOMAIN

URL = "http://probeglass.test:8080"
KEY = "pgr_testkey"
SUMMARY = json.loads((Path(__file__).parent / "fixtures" / "summary.json").read_text())
VERSION = {"version": "0.5.0", "build": "0.5.0", "commit": "", "build_date": "", "channel": "release"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/probeglass."""
    return


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="probeglass.test",
        unique_id=URL,
        data={CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True},
    )


@pytest.fixture
def mock_api(aioclient_mock):
    """A ProbeGlass that answers both calls."""
    aioclient_mock.get(f"{URL}/api/version", json=VERSION)
    aioclient_mock.get(f"{URL}/api/summary", json=SUMMARY)
    return aioclient_mock

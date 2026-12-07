"""Polls ProbeGlass and keeps the latest summary for every entity."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ProbeGlassAuthError, ProbeGlassClient, ProbeGlassError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

type ProbeGlassConfigEntry = ConfigEntry[ProbeGlassCoordinator]


@dataclass
class ProbeGlassData:
    """One poll: the header figures and the sensors keyed by their id."""

    summary: dict[str, Any]
    sensors: dict[int, dict[str, Any]]


class ProbeGlassCoordinator(DataUpdateCoordinator[ProbeGlassData]):
    """Fetches /api/summary on a fixed interval."""

    config_entry: ProbeGlassConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ProbeGlassConfigEntry, client: ProbeGlassClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client = client
        self.server_version: str | None = None

    async def _async_setup(self) -> None:
        try:
            info = await self.client.version()
        except ProbeGlassError as err:
            raise UpdateFailed(f"ProbeGlass is not reachable: {err}") from err
        self.server_version = info.get("version")

    async def _async_update_data(self) -> ProbeGlassData:
        try:
            raw = await self.client.summary()
        except ProbeGlassAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ProbeGlassError as err:
            raise UpdateFailed(f"could not read ProbeGlass: {err}") from err
        sensors = {int(s["id"]): s for s in raw.get("sensors") or [] if "id" in s}
        return ProbeGlassData(summary=raw.get("summary") or {}, sensors=sensors)

"""Base entities: one device for the installation, one per ProbeGlass sensor."""

from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_URL
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ProbeGlassCoordinator


def hub_device(coordinator: ProbeGlassCoordinator) -> DeviceInfo:
    """The installation itself, which every sensor hangs off."""
    entry = coordinator.config_entry
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="ProbeGlass",
        manufacturer="ProbeGlass",
        model="Homelab monitor",
        sw_version=coordinator.server_version,
        configuration_url=entry.data[CONF_URL],
        entry_type=DeviceEntryType.SERVICE,
    )


class ProbeGlassHubEntity(CoordinatorEntity[ProbeGlassCoordinator]):
    """An entity about the whole installation."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ProbeGlassCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_device_info = hub_device(coordinator)

    @property
    def summary(self) -> dict[str, Any]:
        return self.coordinator.data.summary


class ProbeGlassSensorEntity(CoordinatorEntity[ProbeGlassCoordinator]):
    """An entity about one sensor ProbeGlass watches."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ProbeGlassCoordinator, sensor_id: int, key: str) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self.sensor_id = sensor_id
        self._attr_unique_id = f"{entry_id}_{sensor_id}_{key}"
        data = coordinator.data.sensors[sensor_id]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{sensor_id}")},
            name=data.get("name") or f"Sensor {sensor_id}",
            manufacturer="ProbeGlass",
            model=str(data.get("type") or "sensor").upper(),
            via_device=(DOMAIN, entry_id),
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def sensor(self) -> dict[str, Any]:
        """The sensor's latest data; only read while available."""
        return self.coordinator.data.sensors[self.sensor_id]

    @property
    def available(self) -> bool:
        return super().available and self.sensor_id in self.coordinator.data.sensors

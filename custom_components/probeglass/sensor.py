"""Sensors: status, latency and uptime per sensor, and the header figures."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import STATUS_UNKNOWN, STATUSES
from .coordinator import ProbeGlassConfigEntry, ProbeGlassCoordinator
from .entity import ProbeGlassHubEntity, ProbeGlassSensorEntity

PARALLEL_UPDATES = 0


def _round(value: Any, digits: int) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return None


def _status(data: dict[str, Any]) -> str:
    status = data.get("status")
    return status if status in STATUSES else STATUS_UNKNOWN


def _probed(data: dict[str, Any]) -> bool:
    """A latency of zero from a sensor never probed, or paused, is not a measurement."""
    return _status(data) not in ("paused", STATUS_UNKNOWN)


@dataclass(frozen=True, kw_only=True)
class ProbeGlassSensorDescription(SensorEntityDescription):
    """Describes a per-sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any]
    available_fn: Callable[[dict[str, Any]], bool] = lambda _d: True


SENSOR_DESCRIPTIONS: tuple[ProbeGlassSensorDescription, ...] = (
    ProbeGlassSensorDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=STATUSES,
        value_fn=_status,
    ),
    ProbeGlassSensorDescription(
        key="latency",
        translation_key="latency",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: _round(d.get("latency_ms"), 2),
        available_fn=_probed,
    ),
    ProbeGlassSensorDescription(
        key="uptime_24h",
        translation_key="uptime_24h",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: _round(d.get("uptime_24h"), 3),
    ),
    ProbeGlassSensorDescription(
        key="uptime_7d",
        translation_key="uptime_7d",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _round(d.get("uptime_7d"), 3),
    ),
    ProbeGlassSensorDescription(
        key="uptime_30d",
        translation_key="uptime_30d",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _round(d.get("uptime_30d"), 3),
    ),
    ProbeGlassSensorDescription(
        key="status_since",
        translation_key="status_since",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: dt_util.parse_datetime(d["since"]) if d.get("since") else None,
    ),
)


@dataclass(frozen=True, kw_only=True)
class ProbeGlassHubDescription(SensorEntityDescription):
    """Describes an entity about the whole installation."""

    value_fn: Callable[[dict[str, Any]], Any]


HUB_DESCRIPTIONS: tuple[ProbeGlassHubDescription, ...] = (
    *(
        ProbeGlassHubDescription(
            key=f"sensors_{key}",
            translation_key=f"sensors_{key}",
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=lambda s, key=key: int(s.get(key) or 0),
        )
        for key in ("total", "up", "warn", "down", "paused")
    ),
    ProbeGlassHubDescription(
        key="uptime_24h",
        translation_key="uptime_24h",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda s: _round(s.get("uptime_24h"), 3),
    ),
    ProbeGlassHubDescription(
        key="avg_latency",
        translation_key="avg_latency",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda s: _round(s.get("avg_latency_ms"), 2),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ProbeGlassConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(ProbeGlassHubSensor(coordinator, d) for d in HUB_DESCRIPTIONS)

    known: set[int] = set()

    @callback
    def add_new() -> None:
        new = [i for i in coordinator.data.sensors if i not in known]
        known.update(new)
        if new:
            async_add_entities(
                ProbeGlassSensor(coordinator, i, d) for i in new for d in SENSOR_DESCRIPTIONS
            )

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class ProbeGlassHubSensor(ProbeGlassHubEntity, SensorEntity):
    """A header figure of the dashboard."""

    entity_description: ProbeGlassHubDescription

    def __init__(self, coordinator: ProbeGlassCoordinator, description: ProbeGlassHubDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.summary)


class ProbeGlassSensor(ProbeGlassSensorEntity, SensorEntity):
    """One figure of one ProbeGlass sensor."""

    entity_description: ProbeGlassSensorDescription

    def __init__(
        self, coordinator: ProbeGlassCoordinator, sensor_id: int, description: ProbeGlassSensorDescription
    ) -> None:
        super().__init__(coordinator, sensor_id, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self.sensor)

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.sensor)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "status":
            return None
        d = self.sensor
        return {
            "message": d.get("message") or None,
            "excuse": d.get("excuse") or None,
            "type": d.get("type"),
            "group": d.get("group") or None,
            "site": d.get("site") or None,
            "fail_streak": d.get("fail_streak", 0),
        }

"""Binary sensors: is each sensor reachable, and is anything down at all."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATUS_DOWN, STATUS_UP, STATUS_WARN
from .coordinator import ProbeGlassConfigEntry, ProbeGlassCoordinator
from .entity import ProbeGlassHubEntity, ProbeGlassSensorEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ProbeGlassConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([ProbeGlassProblem(coordinator)])

    known: set[int] = set()

    @callback
    def add_new() -> None:
        new = [i for i in coordinator.data.sensors if i not in known]
        known.update(new)
        if new:
            async_add_entities(ProbeGlassReachable(coordinator, i) for i in new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class ProbeGlassProblem(ProbeGlassHubEntity, BinarySensorEntity):
    """On while at least one sensor is down."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_translation_key = "problem"

    def __init__(self, coordinator: ProbeGlassCoordinator) -> None:
        super().__init__(coordinator, "problem")

    @property
    def is_on(self) -> bool:
        return int(self.summary.get("down") or 0) > 0

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        down = [
            s.get("name", "")
            for s in self.coordinator.data.sensors.values()
            if s.get("status") == STATUS_DOWN
        ]
        return {"down_sensors": sorted(down)}


class ProbeGlassReachable(ProbeGlassSensorEntity, BinarySensorEntity):
    """On while the sensor answers: up, or up but slow (warn)."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_translation_key = "reachable"

    def __init__(self, coordinator: ProbeGlassCoordinator, sensor_id: int) -> None:
        super().__init__(coordinator, sensor_id, "reachable")

    @property
    def is_on(self) -> bool | None:
        status = self.sensor.get("status")
        if status in (STATUS_UP, STATUS_WARN):
            return True
        if status == STATUS_DOWN:
            return False
        return None  # paused or not probed yet: nothing to say

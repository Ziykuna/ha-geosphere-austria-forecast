"""Sensor platform for the GeoSphere Austria Forecast integration."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import (
    GeoSphereAustriaForecastConfigEntry,
    GeoSphereAustriaForecastCoordinator,
)

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class GeoSphereAustriaForecastSensorEntityDescription(SensorEntityDescription):
    """Describes a GeoSphere Austria Forecast sensor."""

    value_fn: Callable[[GeoSphereAustriaForecastCoordinator], datetime | None]
    # Shows the last successful update while later updates fail.
    available_while_failing: bool = False


SENSORS: tuple[GeoSphereAustriaForecastSensorEntityDescription, ...] = (
    GeoSphereAustriaForecastSensorEntityDescription(
        key="model_run",
        translation_key="model_run",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda coordinator: coordinator.data.reference_time,
    ),
    GeoSphereAustriaForecastSensorEntityDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda coordinator: coordinator.last_update_success_time,
        available_while_failing=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GeoSphereAustriaForecastConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors for the location."""
    async_add_entities(
        GeoSphereAustriaForecastSensor(entry.runtime_data, description)
        for description in SENSORS
    )


class GeoSphereAustriaForecastSensor(
    CoordinatorEntity[GeoSphereAustriaForecastCoordinator], SensorEntity
):
    """Sensor for one GeoSphere Austria Forecast location."""

    _attr_attribution = "Data provided by GeoSphere Austria"
    _attr_has_entity_name = True
    entity_description: GeoSphereAustriaForecastSensorEntityDescription

    def __init__(
        self,
        coordinator: GeoSphereAustriaForecastCoordinator,
        description: GeoSphereAustriaForecastSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    @override
    def available(self) -> bool:
        """Return if the sensor is available."""
        return super().available or self.entity_description.available_while_failing

    @property
    @override
    def native_value(self) -> datetime | None:
        """Return the timestamp."""
        return self.entity_description.value_fn(self.coordinator)

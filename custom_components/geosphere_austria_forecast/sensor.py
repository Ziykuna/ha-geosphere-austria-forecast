"""Sensor platform for the GeoSphere Austria Forecast integration."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import override

from zamg import NwpForecastRecord

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfIrradiance,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .coordinator import (
    GeoSphereAustriaForecastConfigEntry,
    GeoSphereAustriaForecastCoordinator,
)
from .forecast import (
    PRECIPITATION_TYPES,
    RECORD_INTERVAL,
    precipitation_type,
    record_at,
    sunshine_minutes,
)

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class GeoSphereAustriaForecastSensorEntityDescription(SensorEntityDescription):
    """Describes a GeoSphere Austria Forecast sensor."""

    value_fn: Callable[[GeoSphereAustriaForecastCoordinator], datetime | None]
    # Shows the last successful update while later updates fail.
    available_while_failing: bool = False


@dataclass(frozen=True, kw_only=True)
class GeoSphereAustriaForecastHourSensorEntityDescription(SensorEntityDescription):
    """Describes a sensor for a forecast value of the current hour."""

    value_fn: Callable[[NwpForecastRecord], StateType]
    # Zero for a value that is valid at the record's time instead of covering
    # the hour that ends at it.
    record_offset: timedelta = RECORD_INTERVAL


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

HOUR_SENSORS: tuple[GeoSphereAustriaForecastHourSensorEntityDescription, ...] = (
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="sunshine_duration",
        translation_key="sunshine_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value_fn=sunshine_minutes,
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="global_radiation",
        translation_key="global_radiation",
        device_class=SensorDeviceClass.IRRADIANCE,
        native_unit_of_measurement=UnitOfIrradiance.WATTS_PER_SQUARE_METER,
        suggested_display_precision=0,
        value_fn=lambda record: record.surface_global_radiation,
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="snow_limit",
        translation_key="snow_limit",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=0,
        value_fn=lambda record: record.snow_limit,
        record_offset=timedelta(),
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="precipitation_type",
        translation_key="precipitation_type",
        device_class=SensorDeviceClass.ENUM,
        options=list(PRECIPITATION_TYPES.values()),
        value_fn=precipitation_type,
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="rain",
        translation_key="rain",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda record: record.rainfall,
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="snowfall",
        translation_key="snowfall",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda record: record.snowfall,
    ),
    GeoSphereAustriaForecastHourSensorEntityDescription(
        key="cape",
        translation_key="cape",
        native_unit_of_measurement="J/kg",
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda record: record.convective_available_potential_energy,
        record_offset=timedelta(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GeoSphereAustriaForecastConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors for the location."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(
                GeoSphereAustriaForecastSensor(coordinator, description)
                for description in SENSORS
            ),
            *(
                GeoSphereAustriaForecastHourSensor(coordinator, description)
                for description in HOUR_SENSORS
            ),
        ]
    )


class GeoSphereAustriaForecastBaseSensor(
    CoordinatorEntity[GeoSphereAustriaForecastCoordinator], SensorEntity
):
    """Base sensor for one GeoSphere Austria Forecast location."""

    _attr_attribution = "Data provided by GeoSphere Austria"
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GeoSphereAustriaForecastCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"
        self._attr_device_info = coordinator.device_info


class GeoSphereAustriaForecastSensor(GeoSphereAustriaForecastBaseSensor):
    """Sensor for information about the forecast."""

    entity_description: GeoSphereAustriaForecastSensorEntityDescription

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


class GeoSphereAustriaForecastHourSensor(GeoSphereAustriaForecastBaseSensor):
    """Sensor for a forecast value of the current hour."""

    entity_description: GeoSphereAustriaForecastHourSensorEntityDescription

    @override
    async def async_added_to_hass(self) -> None:
        """Switch to the next record at every full hour."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_utc_time_change(
                self.hass, self._async_hour_changed, minute=0, second=0
            )
        )

    @callback
    def _async_hour_changed(self, now: datetime) -> None:
        """Update the state for the new hour."""
        self.async_write_ha_state()

    @property
    @override
    def native_value(self) -> StateType:
        """Return the forecast value for the current hour."""
        record = record_at(
            self.coordinator.data.records,
            dt_util.utcnow() + self.entity_description.record_offset,
        )
        if record is None:
            return None
        return self.entity_description.value_fn(record)

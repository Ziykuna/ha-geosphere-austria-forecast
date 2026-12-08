"""Forecast record helpers for the GeoSphere Austria Forecast integration."""

from datetime import datetime, timedelta

from zamg import NwpForecastRecord

# Gusts, precipitation, sunshine, and radiation cover the hour that ends at a
# record's time; the other values are valid at that time.
RECORD_INTERVAL = timedelta(hours=1)

PRECIPITATION_TYPES = {
    0: "no_precipitation",
    1: "rain",
    3: "freezing_rain",
    5: "dry_snow",
    6: "wet_snow",
    7: "rain_and_snow",
    8: "ice_pellets",
    9: "graupel",
    10: "hail",
    11: "drizzle",
    12: "freezing_drizzle",
    193: "moist_snow",
    201: "intermittent_rain",
    205: "intermittent_snow",
    206: "intermittent_dry_snow",
    207: "intermittent_rain_snow_mixture",
    213: "intermittent_wet_snow",
}


def record_at(
    records: tuple[NwpForecastRecord, ...], time: datetime
) -> NwpForecastRecord | None:
    """Return the record for the hour that starts at or before the given time."""
    return next(
        (
            record
            for record in records
            if record.valid_time <= time < record.valid_time + RECORD_INTERVAL
        ),
        None,
    )


def precipitation_type(record: NwpForecastRecord) -> str | None:
    """Return the name of the most severe precipitation type."""
    if record.severe_precipitation_type is None:
        return None
    return PRECIPITATION_TYPES.get(int(record.severe_precipitation_type))


def sunshine_minutes(record: NwpForecastRecord) -> float | None:
    """Return the sunshine duration in minutes."""
    if record.sunshine_duration is None:
        return None
    return round(record.sunshine_duration / 60, 1)

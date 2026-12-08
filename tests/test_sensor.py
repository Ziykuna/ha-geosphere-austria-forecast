"""Test the GeoSphere Austria Forecast sensor platform."""

from datetime import timedelta
from unittest.mock import MagicMock

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion
from zamg import ZamgApiError

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import init_integration

MODEL_RUN = "sensor.pixendorf_model_run"
LAST_UPDATE = "sensor.pixendorf_last_update"
PRECIPITATION_TYPE = "sensor.pixendorf_precipitation_type"
SNOW_LIMIT = "sensor.pixendorf_snow_limit"
SUNSHINE_DURATION = "sensor.pixendorf_sunshine_duration"


@pytest.fixture
def platforms() -> list[Platform]:
    """Set up only the sensor platform."""
    return [Platform.SENSOR]


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "mock_nwp_client")
async def test_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the state of the sensors."""
    await init_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


async def test_last_update_without_new_model_run(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_nwp_client: MagicMock,
) -> None:
    """Test the last update moves on while the model run stays the same."""
    await init_integration(hass, mock_config_entry)

    freezer.tick(timedelta(hours=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert mock_nwp_client.get_forecast.await_count == 2
    assert hass.states.get(MODEL_RUN).state == "2026-09-26T03:00:00+00:00"
    assert hass.states.get(LAST_UPDATE).state == "2026-09-26T06:10:00+00:00"


async def test_last_update_while_failing(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_nwp_client: MagicMock,
) -> None:
    """Test the last successful update stays visible while updates fail."""
    await init_integration(hass, mock_config_entry)

    mock_nwp_client.get_forecast.side_effect = ZamgApiError("Error", status_code=500)
    freezer.tick(timedelta(hours=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(MODEL_RUN).state == STATE_UNAVAILABLE
    assert hass.states.get(LAST_UPDATE).state == "2026-09-26T05:10:00+00:00"


@pytest.mark.usefixtures("mock_nwp_client")
async def test_disabled_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the sensors that are disabled by default."""
    await init_integration(hass, mock_config_entry)

    assert {
        entry.entity_id
        for entry in er.async_entries_for_config_entry(
            entity_registry, mock_config_entry.entry_id
        )
        if entry.disabled
    } == {"sensor.pixendorf_cape", "sensor.pixendorf_rain", "sensor.pixendorf_snowfall"}


async def test_next_hour_without_request(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_nwp_client: MagicMock,
) -> None:
    """Test the sensors move to the next hour at the full hour."""
    freezer.move_to("2026-09-26T05:46:00+00:00")
    await init_integration(hass, mock_config_entry)
    # The hour from 05:00 to 06:00 ends with the record valid at 06:00.
    assert hass.states.get(SUNSHINE_DURATION).state == "50.8"
    assert hass.states.get(SNOW_LIMIT).state == "2800.0"
    assert hass.states.get(PRECIPITATION_TYPE).state == "drizzle"

    freezer.move_to("2026-09-26T06:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(SUNSHINE_DURATION).state == "45.0"
    assert hass.states.get(SNOW_LIMIT).state == "2750.5"
    assert hass.states.get(PRECIPITATION_TYPE).state == "intermittent_dry_snow"
    assert mock_nwp_client.get_forecast.await_count == 1


@pytest.mark.parametrize(
    ("now", "sunshine_duration"),
    [
        pytest.param("2026-09-26T10:10:00+00:00", "0.0", id="unknown_type"),
        pytest.param("2026-09-26T11:10:00+00:00", STATE_UNKNOWN, id="no_values"),
        pytest.param("2026-09-26T12:10:00+00:00", STATE_UNKNOWN, id="after"),
    ],
)
@pytest.mark.usefixtures("mock_nwp_client")
async def test_missing_values(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    now: str,
    sunshine_duration: str,
) -> None:
    """Test unknown precipitation types, missing values, and a missing record."""
    freezer.move_to(now)
    await init_integration(hass, mock_config_entry)

    assert hass.states.get(SUNSHINE_DURATION).state == sunshine_duration
    assert hass.states.get(PRECIPITATION_TYPE).state == STATE_UNKNOWN

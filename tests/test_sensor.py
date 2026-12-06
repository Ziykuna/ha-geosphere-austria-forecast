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

from homeassistant.const import STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import init_integration

MODEL_RUN = "sensor.pixendorf_model_run"
LAST_UPDATE = "sensor.pixendorf_last_update"


@pytest.fixture
def platforms() -> list[Platform]:
    """Set up only the sensor platform."""
    return [Platform.SENSOR]


@pytest.mark.usefixtures("mock_nwp_client")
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

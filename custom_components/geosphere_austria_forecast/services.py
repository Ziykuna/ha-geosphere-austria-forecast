"""Services for the GeoSphere Austria Forecast integration."""

from homeassistant.components.weather import DOMAIN as WEATHER_DOMAIN
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.helpers import service

from .const import DOMAIN

SERVICE_GET_FORECASTS_EXTRA = "get_forecasts_extra"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Set up the services."""
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        SERVICE_GET_FORECASTS_EXTRA,
        entity_domain=WEATHER_DOMAIN,
        schema=None,
        func="async_get_forecasts_extra",
        supports_response=SupportsResponse.ONLY,
    )

# GeoSphere Austria Forecast

The **GeoSphere Austria Forecast** custom integration for Home Assistant provides hourly weather forecasts from the weather model of [GeoSphere Austria](https://www.geosphere.at), the Austrian national weather service (formerly known as ZAMG). You can add any location in Austria and the surrounding area.

The forecast comes from a numerical weather prediction model with a resolution of about 1 km. The model calculates a new forecast every three hours, each reaching up to about two and a half days ahead.

Forecast data is provided by GeoSphere Austria under the [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) license. This integration is not affiliated with or endorsed by GeoSphere Austria.

To get current measurements from a GeoSphere Austria weather station instead, use the built-in [GeoSphere Austria](https://www.home-assistant.io/integrations/zamg/) integration. For official weather warnings, use the built-in [GeoSphere Austria Warnings](https://www.home-assistant.io/integrations/geosphere_austria_warnings/) integration.

## Use cases

- Show the hourly forecast for your home on a dashboard.
- Close the awnings when the forecast shows strong wind gusts.
- Skip watering the garden when rain is expected in the next few hours.

## Prerequisites

- Home Assistant 2026.12.0 or later.
- The location must be within the area covered by the forecast model: Austria and the surrounding area, from about 43.0° to 51.5° north and from 5.0° to 22.6° east. No account or API key is required.

## Installation

Install **GeoSphere Austria Forecast** from the Home Assistant Marketplace and restart Home Assistant.

<!-- ha-marketplace:exclude-start -->
### Manual installation

1. Copy the `custom_components/geosphere_austria_forecast` folder of this repository into the `custom_components` folder of your Home Assistant configuration.
2. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

Go to **Settings** > **Devices & services**, select **Add integration**, and choose **GeoSphere Austria Forecast**.

**Location**: The location to get the forecast for. Defaults to the home location set in your Home Assistant configuration. If you keep the home location, the location gets the name of your home, as set under **Settings** > **System** > **General**. Otherwise, it is named after its coordinates. You can rename it afterward.

## Adding more locations

Each location is a separate entry with its own weather entity. To get the forecast for more than one location, add the integration again and select a different location.

Locations that are close together can fall into the same 1 km cell of the forecast model. Such a location is not added again, because it would get the same forecast, and the form shows **Location is already configured**.

## Supported functionality

Each location adds one service device with a weather entity and sensors.

### Weather

The weather entity shows the forecast for the current hour. Its state is the expected weather condition, and it provides the following values:

- Temperature
- Humidity
- Cloud coverage
- Air pressure at sea level
- Wind speed and wind bearing
- Wind gust speed

The hourly forecast starts with the current hour and includes:

- Condition
- Temperature
- Humidity
- Cloud coverage
- Precipitation, including snow
- Air pressure at sea level
- Wind speed, wind gust speed, and wind bearing

Clear hours are shown as clear night when the sun is below the horizon at the location.

All values are forecasts from the weather model, not measurements. Precipitation and wind gusts in a forecast entry cover the hour that ends at its time. For example, the entry for 14:00 shows the precipitation and the strongest wind gust expected between 13:00 and 14:00. The other values are expected for the time of the entry.

To use the hourly forecast in automations and templates, use the [`weather.get_forecasts`](https://www.home-assistant.io/integrations/weather/#examples) action. The weather integration documentation shows an example.

### Sensors

The following sensors show the forecast for the current hour:

- **Sunshine duration**: How many minutes of sunshine are expected during the hour.
- **Global radiation**: The expected solar radiation on the ground during the hour.
- **Snow limit**: The height above ground where falling snow melts, at the start of the hour.
- **Precipitation type**: The most severe type of precipitation expected during the hour, such as drizzle or wet snow.
- **Rain** (disabled by default): The amount of rain expected during the hour.
- **Snowfall** (disabled by default): The amount of snow expected during the hour, as the depth of the melted water.
- **CAPE** (disabled by default): The convective available potential energy at the start of the hour. Higher values mean that thunderstorms can become stronger.

Two diagnostic sensors show how current the forecast is:

- **Model run**: The reference time of the model run the forecast comes from, as GeoSphere Austria provides it. A new model run is available every three hours and is published some time after its reference time, so this sensor changes less often than the integration updates.
- **Last update**: The time the integration last fetched the forecast successfully, even if the forecast has not changed since. While updates fail, it keeps showing the last successful update.

## Actions

### Get extra forecast data

The `geosphere_austria_forecast.get_forecasts_extra` action returns the hourly values that the `weather.get_forecasts` action does not include. Both actions return the same hours. Select one or more weather entities of this integration as the target.

```yaml
action: geosphere_austria_forecast.get_forecasts_extra
target:
  entity_id: weather.home
response_variable: extra
```

The response contains a `forecast` list for each weather entity. Each entry has the following values. A value is empty (`null`) if it is not available.

| Value | Description | Applies to |
| --- | --- | --- |
| `datetime` | Time of the entry | |
| `sunshine_duration` | Sunshine duration in minutes | Hour before |
| `global_radiation` | Global radiation in W/m² | Hour before |
| `rain` | Rain in mm | Hour before |
| `snowfall` | Snow in mm of melted water | Hour before |
| `snow_limit` | Height above ground where falling snow melts, in m | Time of the entry |
| `cape` | Convective available potential energy in J/kg | Time of the entry |
| `precipitation_type` | Most severe precipitation type, such as `drizzle` | Hour before |

The precipitation types are `no_precipitation`, `rain`, `freezing_rain`, `dry_snow`, `wet_snow`, `rain_and_snow`, `ice_pellets`, `graupel`, `hail`, `drizzle`, `freezing_drizzle`, `moist_snow`, `intermittent_rain`, `intermittent_snow`, `intermittent_dry_snow`, `intermittent_rain_snow_mixture`, and `intermittent_wet_snow`.

## Data updates

The integration polls the forecast once per hour for each location. At the start of every hour, the weather entity and the sensors move on to the forecast for the new hour without a new request.

GeoSphere Austria allows 240 forecast requests per hour and 5 per second. Adding a location requests its forecast once to check the location and once more to set it up. When it updates the forecasts, the integration sends no more than 5 requests per second for all locations together. Using the forecast actions does not cause any requests.

## Known limitations

- Only an hourly forecast is available. The integration does not provide a daily forecast.
- The weather forecast of Home Assistant has no fields for values such as sunshine duration, global radiation, and snow limit, so weather cards cannot show them. Use the sensors or the **Get extra forecast data** action instead.
- The GeoSphere Austria service can be slow to respond. Adding a location can take up to a minute.

## Troubleshooting

### The location is outside the area covered by the GeoSphere Austria forecast model

The selected location is outside the area of the forecast model. Select a location in Austria or the surrounding area.

### Failed to connect

The GeoSphere Austria service could not be reached or did not respond in time. Try again later. If the problem persists, check your internet connection.

### Entities are unavailable

The forecast could not be updated. The **Last update** sensor shows when the last update succeeded. Home Assistant tries again automatically, and the entities recover once the GeoSphere Austria service is available again. Each location is retried on its own, so a problem with one location does not affect the others.

## Removing the integration

Go to **Settings** > **Devices & services**, select **GeoSphere Austria Forecast**, and delete the entry of each location. No extra steps are required. To remove the integration itself, uninstall it in the Home Assistant Marketplace and restart Home Assistant.

<!-- ha-marketplace:exclude-start -->
## Development

```bash
uv sync --group dev
uv run pytest --cov=custom_components.geosphere_austria_forecast --cov-report=term-missing
```

## License

Apache License 2.0, see [LICENSE](LICENSE).
<!-- ha-marketplace:exclude-end -->

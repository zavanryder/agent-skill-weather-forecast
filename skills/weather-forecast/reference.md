# Weather Forecast — API Reference

Uses [Open-Meteo](https://open-meteo.com/) (no API key). Two steps: geocode place name → fetch forecast by coordinates.

## 1. Geocoding

**Endpoint:** `GET https://geocoding-api.open-meteo.com/v1/search`

| Param        | Required | Default | Description |
|-------------|----------|---------|--------------|
| `name`      | Yes      | —       | City or place name (min 2 chars). |
| `count`     | No       | 10      | Max results (1–100). |
| `language`  | No       | en      | Language code. |
| `countryCode` | No     | —       | ISO 3166-1 alpha-2 (e.g. US, CA, AU). |

**Example:**  
`https://geocoding-api.open-meteo.com/v1/search?name=Springfield&countryCode=US&count=1`

**Response:** `results[]` with `name`, `latitude`, `longitude`, `timezone`, `country_code`, `admin1` (state/province), etc. Use the first result (or pick by state/country) and take `latitude`, `longitude`, `timezone` for the forecast call.

## 2. Forecast

**Endpoint:** `GET https://api.open-meteo.com/v1/forecast`

| Param           | Required | Default | Description |
|----------------|----------|---------|-------------|
| `latitude`     | Yes      | —       | WGS84. |
| `longitude`    | Yes      | —       | WGS84. |
| `forecast_days`| No       | 7       | 1–16. |
| `timezone`     | No       | GMT     | Use `auto` to use location’s zone. |
| `daily`        | No       | —       | Comma-separated list (see below). |
| `temperature_unit` | No   | celsius | `celsius` or `fahrenheit`. Use **fahrenheit** for English default. |
| `precipitation_unit` | No  | mm      | `mm` or `inch`. Use **inch** for English default. |

**Units (skill default = English):**  
- **English:** `temperature_unit=fahrenheit`, `precipitation_unit=inch`.  
- **Metric (when user prefers):** `temperature_unit=celsius`, `precipitation_unit=mm`.

**Recommended `daily`:**  
`weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max`

**Example (English units):**  
`...&temperature_unit=fahrenheit&precipitation_unit=inch&daily=...`

**Example (metric):**  
`...&temperature_unit=celsius&precipitation_unit=mm&daily=...`

**Response:** `daily` object with `time[]`, `weathercode[]`, `temperature_2m_max[]`, `temperature_2m_min[]`, `precipitation_sum[]`, `precipitation_probability_max[]` (and any other requested `daily` vars). All arrays are aligned by index (same index = same day).

## WMO weather codes (daily conditions)

Use for human-readable condition text. For daily data, the code is the “worst” condition of the day.

| Code | Description |
|------|-------------|
| 0 | Clear |
| 1 | Mainly clear |
| 2 | Partly cloudy |
| 3 | Overcast |
| 45 | Fog |
| 48 | Rime fog |
| 51–55 | Drizzle (light → heavy) |
| 56–57 | Freezing drizzle |
| 61–65 | Rain (light → heavy) |
| 66–67 | Freezing rain |
| 71–77 | Snow (light → heavy, snow grains) |
| 80–82 | Showers (light → heavy) |
| 85–86 | Snow showers |
| 95 | Thunderstorm |
| 96, 99 | Thunderstorm with hail |

## Disambiguation

- **Same city name in different countries:** set `countryCode` in the geocoding request (e.g. US, CA, GB, AU).
- **Same name within a country:** request more results (`count=10` or more) and filter by `admin1` (state/province/territory) in the JSON, or use a more specific `name` (e.g. “Springfield, IL”).

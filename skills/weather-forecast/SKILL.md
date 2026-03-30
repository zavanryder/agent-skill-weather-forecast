---
name: weather-forecast
description: Returns a multi-day weather forecast for a given city. Use when the user asks for weather, forecast, or conditions for a city (with optional state, territory, country, or province and number of days).
---

# Weather Forecast

Return a weather forecast for a location using **city** (required), optional **days** (default 3), and optional **state**, **territory**, **country**, or **province** to disambiguate.

## Inputs

| Input   | Required | Default | Notes |
|--------|----------|---------|--------|
| city   | Yes      | —       | City name |
| days   | No       | 3       | 1–16 |
| units  | No       | english | `english` (°F, in) or `metric` (°C, mm). Use metric only if the user prefers it. |
| country | No | — | ISO 3166-1 alpha-2 code (e.g. `US`, `CA`) used to disambiguate. |
| state / province / territory | No | — | Use to narrow or disambiguate; accepts full name or abbreviation/code when supported (e.g. `Illinois`, `IL`). |

## Steps

1. **Resolve location**  
   Use the script to geocode and fetch the forecast, or follow [reference.md](reference.md) to call the APIs directly.

2. **Run the script** (preferred):
   ```bash
   python3 skills/weather-forecast/scripts/fetch_forecast.py --city "CITY" [--days N] [--units english|metric] [--country CC] [--state NAME|CODE]
   ```
   `--province` and `--territory` are aliases for `--state`.
   Default is `--units english`. Use `--units metric` only when the user asks for Celsius/metric.
   Script prints JSON; format the result for the user using [assets/output-template.md](assets/output-template.md) and [reference.md](reference.md) (WMO codes).

3. **On script failure or ambiguous results**  
   If the script is missing or fails, use the HTTP APIs described in [reference.md](reference.md): geocode first, then request the forecast with the returned coordinates and timezone.
   If the script returns `Ambiguous location`, ask the user to disambiguate with country and/or state/province/territory before retrying.

## Output

Present the forecast in a clear, readable form: location, dates, daily conditions (summary and WMO code description), high/low temps, precipitation, and any notable conditions. Use **English units by default** (°F, inches); use metric (°C, mm) only when the user specifies that preference. Prefer the structure in [assets/output-template.md](assets/output-template.md).

## Resources

- [reference.md](reference.md) — API endpoints, parameters, and WMO weather code list
- [scripts/fetch_forecast.py](scripts/fetch_forecast.py) — Geocode + fetch forecast
- [assets/output-template.md](assets/output-template.md) — Output structure and wording

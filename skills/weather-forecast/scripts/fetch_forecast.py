#!/usr/bin/env python3
"""
Fetch weather forecast for a city using Open-Meteo (no API key).
Usage:
  python fetch_forecast.py --city "City Name" [--days 3] [--units english|metric] [--country US] [--state "State Name"]
Output: JSON to stdout with location and daily forecast. Default units: English (°F, in).
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from typing import List, Optional

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAILY = "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max"


def geocode(city: str, country: Optional[str] = None, state: Optional[str] = None) -> List[dict]:
    params = {"name": city, "count": 20, "format": "json"}
    if country:
        params["countryCode"] = country.strip()[:2].upper()
    url = f"{GEOCODE_URL}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=10) as r:
        data = json.load(r)
    results = data.get("results") or []
    if state and results:
        state_lower = state.lower().strip()
        filtered = [r for r in results if (r.get("admin1") or "").lower() == state_lower]
        if filtered:
            results = filtered
    return results


def forecast(
    lat: float,
    lon: float,
    days: int,
    timezone: str = "auto",
    units: str = "english",
) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "forecast_days": min(16, max(1, days)),
        "timezone": timezone,
        "daily": DAILY,
    }
    if units == "metric":
        params["temperature_unit"] = "celsius"
        params["precipitation_unit"] = "mm"
    else:
        params["temperature_unit"] = "fahrenheit"
        params["precipitation_unit"] = "inch"
    url = f"{FORECAST_URL}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch weather forecast for a city (Open-Meteo).")
    ap.add_argument("--city", required=True, help="City name (required)")
    ap.add_argument("--days", type=int, default=3, help="Forecast days (1–16, default 3)")
    ap.add_argument("--units", choices=("english", "metric"), default="english",
                    help="Units: english (°F, in) or metric (°C, mm). Default: english")
    ap.add_argument("--country", default=None, help="Country code (e.g. US, CA) to disambiguate")
    ap.add_argument("--state", default=None, help="State/territory/province to disambiguate")
    args = ap.parse_args()

    results = geocode(args.city, country=args.country, state=args.state)
    if not results:
        print(json.dumps({"error": "No location found", "query": args.city}), file=sys.stderr)
        sys.exit(1)

    loc = results[0]
    lat = loc["latitude"]
    lon = loc["longitude"]
    tz = loc.get("timezone", "auto")
    name = loc.get("name", args.city)
    admin1 = loc.get("admin1") or ""
    country = loc.get("country", "")

    try:
        fc = forecast(lat, lon, args.days, tz, units=args.units)
    except Exception as e:
        print(json.dumps({"error": str(e), "location": name}), file=sys.stderr)
        sys.exit(2)

    daily = fc.get("daily", {})
    times = daily.get("time", [])
    out = {
        "location": {
            "name": name,
            "admin1": admin1,
            "country": country,
            "timezone": tz,
        },
        "units": args.units,
        "forecast_days": args.days,
        "daily": [
            {
                "date": times[i],
                "weathercode": daily.get("weathercode", [None])[i] if i < len(daily.get("weathercode", [])) else None,
                "temperature_2m_max": daily.get("temperature_2m_max", [None])[i] if i < len(daily.get("temperature_2m_max", [])) else None,
                "temperature_2m_min": daily.get("temperature_2m_min", [None])[i] if i < len(daily.get("temperature_2m_min", [])) else None,
                "precipitation_sum": daily.get("precipitation_sum", [None])[i] if i < len(daily.get("precipitation_sum", [])) else None,
                "precipitation_probability_max": daily.get("precipitation_probability_max", [None])[i] if i < len(daily.get("precipitation_probability_max", [])) else None,
            }
            for i in range(len(times))
        ],
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

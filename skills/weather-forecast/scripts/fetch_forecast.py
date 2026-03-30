#!/usr/bin/env python3
"""
Fetch weather forecast for a city using Open-Meteo (no API key).
Usage:
  python3 fetch_forecast.py --city "City Name" [--days 3] [--units english|metric] [--country US] [--state|--province|--territory "State Name"]
Output: JSON to stdout with location and daily forecast. Default units: English (°F, in).
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAILY = "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max"
MAX_FORECAST_DAYS = 16

US_ADMIN1_ABBREVIATIONS = {
    "Alabama": "AL",
    "Alaska": "AK",
    "Arizona": "AZ",
    "Arkansas": "AR",
    "California": "CA",
    "Colorado": "CO",
    "Connecticut": "CT",
    "Delaware": "DE",
    "District of Columbia": "DC",
    "Florida": "FL",
    "Georgia": "GA",
    "Hawaii": "HI",
    "Idaho": "ID",
    "Illinois": "IL",
    "Indiana": "IN",
    "Iowa": "IA",
    "Kansas": "KS",
    "Kentucky": "KY",
    "Louisiana": "LA",
    "Maine": "ME",
    "Maryland": "MD",
    "Massachusetts": "MA",
    "Michigan": "MI",
    "Minnesota": "MN",
    "Mississippi": "MS",
    "Missouri": "MO",
    "Montana": "MT",
    "Nebraska": "NE",
    "Nevada": "NV",
    "New Hampshire": "NH",
    "New Jersey": "NJ",
    "New Mexico": "NM",
    "New York": "NY",
    "North Carolina": "NC",
    "North Dakota": "ND",
    "Ohio": "OH",
    "Oklahoma": "OK",
    "Oregon": "OR",
    "Pennsylvania": "PA",
    "Rhode Island": "RI",
    "South Carolina": "SC",
    "South Dakota": "SD",
    "Tennessee": "TN",
    "Texas": "TX",
    "Utah": "UT",
    "Vermont": "VT",
    "Virginia": "VA",
    "Washington": "WA",
    "West Virginia": "WV",
    "Wisconsin": "WI",
    "Wyoming": "WY",
    "American Samoa": "AS",
    "Guam": "GU",
    "Northern Mariana Islands": "MP",
    "Puerto Rico": "PR",
    "United States Virgin Islands": "VI",
}

CA_ADMIN1_ABBREVIATIONS = {
    "Alberta": "AB",
    "British Columbia": "BC",
    "Manitoba": "MB",
    "New Brunswick": "NB",
    "Newfoundland and Labrador": "NL",
    "Nova Scotia": "NS",
    "Ontario": "ON",
    "Prince Edward Island": "PE",
    "Quebec": "QC",
    "Saskatchewan": "SK",
    "Northwest Territories": "NT",
    "Nunavut": "NU",
    "Yukon": "YT",
}


def normalize_token(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]", " ", value.lower())).strip()


def _build_admin1_lookup(values: Dict[str, str]) -> Dict[str, str]:
    lookup = {}
    for full_name, abbreviation in values.items():
        full_norm = normalize_token(full_name)
        abbr_norm = normalize_token(abbreviation)
        lookup[full_norm] = abbr_norm
        lookup[abbr_norm] = abbr_norm
    return lookup


ADMIN1_LOOKUPS = {
    "US": _build_admin1_lookup(US_ADMIN1_ABBREVIATIONS),
    "CA": _build_admin1_lookup(CA_ADMIN1_ABBREVIATIONS),
}


def normalize_days(days: int) -> int:
    return min(MAX_FORECAST_DAYS, max(1, days))


def validate_country_code(country: Optional[str]) -> Optional[str]:
    if country is None:
        return None
    code = country.strip().upper()
    if not code:
        return None
    if not re.fullmatch(r"[A-Z]{2}", code):
        raise ValueError("country must be a valid ISO 3166-1 alpha-2 code (e.g. US, CA)")
    return code


def admin1_matches(candidate_admin1: str, requested_admin1: str, country_code: Optional[str] = None) -> bool:
    requested_norm = normalize_token(requested_admin1)
    candidate_norm = normalize_token(candidate_admin1)
    if not requested_norm or not candidate_norm:
        return False
    if requested_norm == candidate_norm:
        return True

    possible_lookups = []
    if country_code:
        possible_lookups.append(ADMIN1_LOOKUPS.get(country_code.upper(), {}))
    else:
        possible_lookups.extend(ADMIN1_LOOKUPS.values())

    for lookup in possible_lookups:
        if not lookup:
            continue
        requested_canonical = lookup.get(requested_norm)
        candidate_canonical = lookup.get(candidate_norm)
        if requested_canonical and requested_canonical == candidate_canonical:
            return True
    return False


def geocode(city: str, country: Optional[str] = None, state: Optional[str] = None) -> List[dict]:
    params = {"name": city, "count": 20, "format": "json"}
    if country:
        params["countryCode"] = country
    url = f"{GEOCODE_URL}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=10) as r:
        data = json.load(r)
    results = data.get("results") or []
    if state and results:
        filtered = [
            r for r in results
            if admin1_matches(r.get("admin1") or "", state, r.get("country_code") or country)
        ]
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
        "forecast_days": normalize_days(days),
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


def error_exit(code: int, error: str, **details: object) -> None:
    payload = {"error": error}
    payload.update(details)
    print(json.dumps(payload), file=sys.stderr)
    raise SystemExit(code)


def build_daily_forecast(daily: dict) -> List[dict]:
    times = daily.get("time") or []
    weathercodes = daily.get("weathercode") or []
    highs = daily.get("temperature_2m_max") or []
    lows = daily.get("temperature_2m_min") or []
    precip_sum = daily.get("precipitation_sum") or []
    precip_probability = daily.get("precipitation_probability_max") or []

    return [
        {
            "date": date,
            "weathercode": weathercodes[i] if i < len(weathercodes) else None,
            "temperature_2m_max": highs[i] if i < len(highs) else None,
            "temperature_2m_min": lows[i] if i < len(lows) else None,
            "precipitation_sum": precip_sum[i] if i < len(precip_sum) else None,
            "precipitation_probability_max": precip_probability[i] if i < len(precip_probability) else None,
        }
        for i, date in enumerate(times)
    ]


def build_ambiguity_candidates(results: List[dict], limit: int = 5) -> List[dict]:
    candidates = []
    for item in results[:limit]:
        candidates.append(
            {
                "name": item.get("name"),
                "admin1": item.get("admin1"),
                "country": item.get("country"),
                "country_code": item.get("country_code"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
            }
        )
    return candidates


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch weather forecast for a city (Open-Meteo).")
    ap.add_argument("--city", required=True, help="City name (required)")
    ap.add_argument("--days", type=int, default=3, help="Forecast days (1–16, default 3)")
    ap.add_argument("--units", choices=("english", "metric"), default="english",
                    help="Units: english (°F, in) or metric (°C, mm). Default: english")
    ap.add_argument("--country", default=None, help="Country code (ISO alpha-2, e.g. US, CA) to disambiguate")
    ap.add_argument("--state", "--province", "--territory", dest="state", default=None,
                    help="State/territory/province to disambiguate (name or abbreviation)")
    args = ap.parse_args()

    try:
        country_code = validate_country_code(args.country)
    except ValueError as e:
        error_exit(1, "Invalid country code", country=args.country, detail=str(e))

    normalized_days = normalize_days(args.days)

    try:
        results = geocode(args.city, country=country_code, state=args.state)
    except urllib.error.HTTPError as e:
        error_exit(2, "Geocoding request failed", stage="geocode", detail=f"HTTP {e.code}")
    except urllib.error.URLError as e:
        error_exit(2, "Geocoding request failed", stage="geocode", detail=str(e.reason))
    except json.JSONDecodeError:
        error_exit(2, "Geocoding response was not valid JSON", stage="geocode")
    except Exception as e:
        error_exit(2, "Geocoding request failed", stage="geocode", detail=str(e))

    if not results:
        error_exit(1, "No location found", query=args.city, country=country_code, state=args.state)

    if len(results) > 1:
        error_exit(
            1,
            "Ambiguous location",
            query=args.city,
            country=country_code,
            state=args.state,
            hint="Provide --state/--province/--territory and/or --country",
            candidates=build_ambiguity_candidates(results),
        )

    loc = results[0]
    lat = loc["latitude"]
    lon = loc["longitude"]
    tz = loc.get("timezone", "auto")
    name = loc.get("name", args.city)
    admin1 = loc.get("admin1") or ""
    country = loc.get("country", "")

    try:
        fc = forecast(lat, lon, normalized_days, tz, units=args.units)
    except urllib.error.HTTPError as e:
        error_exit(2, "Forecast request failed", stage="forecast", location=name, detail=f"HTTP {e.code}")
    except urllib.error.URLError as e:
        error_exit(2, "Forecast request failed", stage="forecast", location=name, detail=str(e.reason))
    except json.JSONDecodeError:
        error_exit(2, "Forecast response was not valid JSON", stage="forecast", location=name)
    except Exception as e:
        error_exit(2, "Forecast request failed", stage="forecast", location=name, detail=str(e))

    daily = fc.get("daily", {})
    out = {
        "location": {
            "name": name,
            "admin1": admin1,
            "country": country,
            "timezone": tz,
        },
        "units": args.units,
        "forecast_days": normalized_days,
        "daily": build_daily_forecast(daily),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

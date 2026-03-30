# agent-skill-weather-forecast

Weather forecast agent skill backed by Open-Meteo geocoding + forecast APIs.

## Location

- Skill definition: `skills/weather-forecast/SKILL.md`
- Reference docs: `skills/weather-forecast/reference.md`
- Output template: `skills/weather-forecast/assets/output-template.md`
- Fetch script: `skills/weather-forecast/scripts/fetch_forecast.py`

## Quick Run

```bash
python3 skills/weather-forecast/scripts/fetch_forecast.py \
  --city "Seattle" \
  --days 3 \
  --units english
```

Use `--country` with an ISO alpha-2 code (for example `US`) and optionally `--state` (or `--province` / `--territory`) to disambiguate.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Behavior Notes

- Default output units are English (`--units english`), metric is opt-in.
- Invalid country codes are rejected with a structured JSON error.
- Ambiguous city matches return candidate locations instead of silently selecting one.

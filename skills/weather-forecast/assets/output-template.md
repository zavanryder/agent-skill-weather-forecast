# Forecast output template

Use this structure when presenting the forecast to the user. Keep it concise; expand only if the user asks for more detail.

## Units

- **Default (English):** temperature in °F, precipitation in inches (in). Use unless the user asks for metric.
- **Metric (when requested):** temperature in °C, precipitation in mm.

The script outputs a `units` field (`english` or `metric`); format numbers using the corresponding symbols.

## Structure

1. **Header**  
   One line: location (city, state/territory/province if present, country) and timezone.

2. **Per day** (for each of the requested days):
   - **Date** (e.g. Fri, Mar 7 or 2025-03-07).
   - **Conditions** — short phrase from the WMO code (see reference.md): e.g. "Partly cloudy", "Light rain", "Clear".
   - **High / Low** — e.g. "High 54°F, Low 39°F" (English) or "High 12°C, Low 4°C" (metric).
   - **Precipitation** — e.g. "Rain: 0.1 in, 40% chance" (English) or "Rain: 2 mm, 40% chance" (metric); or "No rain" when sum is 0 and probability is low.

3. **Optional**  
   If multiple locations matched and one was chosen, add a brief note: "Forecast for Springfield, IL, US."

## Example — English (default)

```
Weather for Berlin, Germany (Europe/Berlin)

Fri, Mar 7   Partly cloudy    High 50°F, Low 37°F   Rain: 0 in, 10% chance
Sat, Mar 8   Light rain       High 46°F, Low 36°F   Rain: 0.2 in, 70% chance
Sun, Mar 9   Overcast         High 45°F, Low 34°F   Rain: 0 in, 20% chance
```

## Example — Metric (when user prefers it)

```
Weather for Berlin, Germany (Europe/Berlin)

Fri, Mar 7   Partly cloudy    High 10°C, Low 3°C   Rain: 0 mm, 10% chance
Sat, Mar 8   Light rain       High 8°C, Low 2°C    Rain: 4 mm, 70% chance
Sun, Mar 9   Overcast         High 7°C, Low 1°C    Rain: 0 mm, 20% chance
```

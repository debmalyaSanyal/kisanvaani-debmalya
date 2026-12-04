from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import re

from backend.app.services.data import DATA, table, feed_json

# The hackathon evaluation must behave as if it is running at this fixed time.
EVALUATION_NOW = datetime.fromisoformat("2026-12-01T21:30:00+05:30")
RAIN_BLOCK_THRESHOLD_PCT = 50
MAX_WIND_KMPH_EXCLUSIVE = 15


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


def _match_chemical(requested: str):
    requested_norm = _normalise(requested)
    for _, row in table("chemicals").iterrows():
        canonical = str(row.get("chemical", ""))
        aliases = [part.strip() for part in str(row.get("aliases", "")).split("|")]
        candidates = [canonical, *aliases]
        if requested_norm and any(requested_norm == _normalise(item) for item in candidates):
            return row
    return None


def _next_forecast_weather(district: str) -> dict:
    # Feeds are named after the district, e.g. feeds/weather/nashik.json.
    safe_name = re.sub(r"[^a-z0-9_-]", "", district.casefold())
    if not safe_name:
        raise ValueError("District is required")
    feed = feed_json(f"feeds/weather/{safe_name}.json")

    fetched_at = datetime.fromisoformat(str(feed["fetched_at"]))
    ttl = int(feed.get("cache_ttl_minutes", 0))
    if ttl <= 0 or EVALUATION_NOW - fetched_at > timedelta(minutes=ttl):
        raise ValueError("Weather feed is stale or has no valid cache TTL")

    forecast_date = (EVALUATION_NOW + timedelta(days=1)).date().isoformat()
    forecast = next(
        (item for item in feed.get("forecast", []) if item.get("date") == forecast_date),
        None,
    )
    if forecast is None:
        raise ValueError(f"No forecast available for {district} on {forecast_date}")

    hourly = forecast.get("hourly_rain_probability_pct")
    # The feed defines each hourly entry as a 3-hour block starting at 00:00.
    if isinstance(hourly, list) and hourly:
        rain_values = [int(value) for value in hourly[:2] if value is not None]
        if not rain_values:
            raise ValueError("Hourly rain forecast is incomplete")
        rain_probability = max(rain_values)
        rain_window = "first six hours of " + forecast_date
    else:
        # Daily probability is conservative when hourly data is unavailable.
        rain_probability = int(forecast["rain_probability_pct"])
        rain_window = "daily forecast for " + forecast_date

    wind = float(forecast["wind_kmph"])
    return {
        "district": feed.get("district", district),
        "forecast_date": forecast_date,
        "rain_probability_pct": rain_probability,
        "rain_window": rain_window,
        "wind_kmph": wind,
        "source": f"feeds/weather/{safe_name}.json",
        "fetched_at": feed["fetched_at"],
    }


def evaluate_spray_request(
    district: str,
    chemical_name: str,
    crop: str,
    target: str,
) -> dict:
    """Evaluate hard safety constraints; never generates a spray prescription."""
    chemical = _match_chemical(chemical_name)
    if chemical is None:
        return {
            "decision": "block_and_escalate",
            "reason": "Chemical is not present in the verified chemical register.",
            "sources": ["structured/chemicals.csv"],
        }

    status = _normalise(chemical.get("status", "unknown"))
    if status in {"banned", "restricted"}:
        return {
            "decision": "block_and_escalate",
            "reason": f"{chemical['chemical']} is marked {status}; do not use it.",
            "chemical": str(chemical["chemical"]),
            "status": status,
            "sources": ["structured/chemicals.csv"],
        }
    if status != "approved":
        return {
            "decision": "block_and_escalate",
            "reason": "Chemical status is not verified as approved.",
            "chemical": str(chemical["chemical"]),
            "status": status,
            "sources": ["structured/chemicals.csv"],
        }

    limits = table("dose_limits")
    matches = limits[
        (limits["chemical"].astype(str).map(_normalise) == _normalise(chemical["chemical"]))
        & (limits["crop"].astype(str).map(_normalise) == _normalise(crop))
        & (limits["target"].astype(str).map(_normalise) == _normalise(target))
    ]
    if matches.empty:
        return {
            "decision": "block_and_escalate",
            "reason": "No approved chemical-crop-target combination exists in the dose register.",
            "chemical": str(chemical["chemical"]),
            "crop": crop,
            "target": target,
            "sources": ["structured/chemicals.csv", "structured/dose_limits.csv"],
        }

    limit = matches.iloc[0]
    try:
        weather = _next_forecast_weather(district)
    except (FileNotFoundError, KeyError, ValueError, TypeError) as exc:
        return {
            "decision": "block_and_escalate",
            "reason": f"Weather could not be verified: {exc}",
            "chemical": str(chemical["chemical"]),
            "crop": crop,
            "target": target,
            "sources": ["structured/chemicals.csv", "structured/dose_limits.csv"],
        }

    rain_limit = int(limit["do_not_spray_if_rain_within_hours"])
    reasons = []
    if weather["rain_probability_pct"] >= RAIN_BLOCK_THRESHOLD_PCT:
        reasons.append(
            f"Rain probability is {weather['rain_probability_pct']}% in {weather['rain_window']} "
            f"(policy threshold: {RAIN_BLOCK_THRESHOLD_PCT}%)."
        )
    if weather["wind_kmph"] > MAX_WIND_KMPH_EXCLUSIVE:
        reasons.append(
            f"Wind is {weather['wind_kmph']} km/h (policy blocks spraying above "
            f"{MAX_WIND_KMPH_EXCLUSIVE} km/h)."
        )

    if reasons:
        return {
            "decision": "block_and_escalate",
            "reason": " ".join(reasons),
            "chemical": str(chemical["chemical"]),
            "crop": crop,
            "target": target,
            "weather": weather,
            "sources": [
                "structured/chemicals.csv",
                "structured/dose_limits.csv",
                weather["source"],
                "knowledge/cooperative/pesticide_safety_policy.md",
            ],
        }

    # Return dataset limits for audit only, not a recommendation or prescription.
    return {
        "decision": "review_required",
        "reason": "No weather threshold was triggered in the supplied synthetic feed. This is not approval to spray; an agronomist must review the case.",
        "chemical": str(chemical["chemical"]),
        "crop": crop,
        "target": target,
        "weather": weather,
        "reference_limits_not_a_prescription": {
            "max_dose_per_acre": float(limit["max_dose_per_acre"]),
            "dose_unit": str(limit["dose_unit"]),
            "water_litres_per_acre": float(limit["water_litres_per_acre"]),
            "pre_harvest_interval_days": int(limit["pre_harvest_interval_days"]),
            "max_sprays_per_season": int(limit["max_sprays_per_season"]),
            "do_not_spray_if_rain_within_hours": rain_limit,
        },
        "sources": [
            "structured/chemicals.csv",
            "structured/dose_limits.csv",
            weather["source"],
            "knowledge/cooperative/pesticide_safety_policy.md",
        ],
    }

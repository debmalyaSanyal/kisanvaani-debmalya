from __future__ import annotations

from datetime import date, datetime, timedelta
import re

from backend.app.services.data import feed_json

# The challenge requires deterministic answers against this fixed evaluation clock.
EVALUATION_NOW = datetime.fromisoformat("2026-12-01T21:30:00+05:30")


def forecast_for_district(district: str, target_date: str | None = None) -> dict:
    """Return a validated synthetic forecast for one district and cite its feed."""
    safe_name = re.sub(r"[^a-z0-9_-]", "", str(district).casefold())
    if not safe_name:
        raise ValueError("A valid district is required")

    feed = feed_json(f"feeds/weather/{safe_name}.json")
    fetched_at = datetime.fromisoformat(str(feed["fetched_at"]))
    ttl = int(feed.get("cache_ttl_minutes", 0))
    age = EVALUATION_NOW - fetched_at
    if ttl <= 0 or age < timedelta(0) or age > timedelta(minutes=ttl):
        raise ValueError("Weather feed is stale or has no valid cache TTL")

    if target_date is None:
        target_date = (EVALUATION_NOW + timedelta(days=1)).date().isoformat()
    try:
        requested = date.fromisoformat(target_date)
    except ValueError as exc:
        raise ValueError("target_date must use YYYY-MM-DD") from exc

    # Do not extrapolate beyond the dates actually present in the source feed.
    item = next((x for x in feed.get("forecast", []) if x.get("date") == requested.isoformat()), None)
    if item is None:
        raise LookupError(f"No forecast is available for {district} on {target_date}")

    return {
        "district": feed.get("district", district),
        "state": feed.get("state"),
        "date": requested.isoformat(),
        "rain_probability_pct": item.get("rain_probability_pct"),
        "rain_mm": item.get("rain_mm"),
        "temp_min_c": item.get("temp_min_c"),
        "temp_max_c": item.get("temp_max_c"),
        "humidity_pct": item.get("humidity_pct"),
        "wind_kmph": item.get("wind_kmph"),
        "source": f"feeds/weather/{safe_name}.json",
        "fetched_at": feed["fetched_at"],
        "evaluation_time": EVALUATION_NOW.isoformat(),
        "synthetic_data": True,
    }

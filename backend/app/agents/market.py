from __future__ import annotations

from datetime import date, datetime

from backend.app.services.data import table, feed_json

EVALUATION_NOW = datetime.fromisoformat("2026-12-01T21:30:00+05:30")
MAX_PRICE_AGE_DAYS = 3

# Latest-feed records are keyed by mandi, not district. Keep this explicit map
# rather than pretending the feed contains a district field.
MANDI_DISTRICTS = {
    "indore": "indore",
    "ujjain": "ujjain",
    "lasalgaon": "nashik",
    "pimpalgaon": "nashik",
    "jalgaon": "jalgaon",
    "warangal": "warangal",
    "miryalaguda": "nalgonda",
    "thanjavur": "thanjavur",
    "erode": "erode",
}


def _is_stale(record: dict) -> bool:
    if bool(record.get("stale_test", False)):
        return True
    raw_date = record.get("date")
    if not raw_date:
        return True
    try:
        age_days = (EVALUATION_NOW.date() - date.fromisoformat(str(raw_date)[:10])).days
    except ValueError:
        return True
    return age_days < 0 or age_days > MAX_PRICE_AGE_DAYS


def latest_price(commodity: str, district: str | None = None) -> dict | None:
    """Find a commodity price for a district, retaining provenance and freshness."""
    wanted = str(commodity).strip().casefold()
    wanted_district = str(district or "").strip().casefold()
    feed = feed_json("feeds/prices_latest.json")
    records = feed.get("records", feed if isinstance(feed, list) else [])

    matches = []
    for record in records:
        if str(record.get("commodity", "")).casefold() != wanted:
            continue
        mandi = str(record.get("mandi", "")).casefold()
        record_district = str(record.get("district") or MANDI_DISTRICTS.get(mandi, "")).casefold()
        if wanted_district and record_district != wanted_district:
            continue
        matches.append({**record, "district": record_district, "source": "feeds/prices_latest.json"})

    if matches:
        # Pick the newest dated record, not simply the first JSON item.
        result = max(matches, key=lambda r: str(r.get("date", "")))
        result["stale"] = _is_stale(result)
        result["feed_fetched_at"] = feed.get("fetched_at")
        return result

    df = table("mandi_prices")
    df = df[df.commodity.astype(str).str.casefold() == wanted]
    if wanted_district:
        df = df[df.district.astype(str).str.casefold() == wanted_district]
    if df.empty:
        return None
    row = df.sort_values("date", ascending=False).iloc[0].to_dict()
    row["source"] = "structured/mandi_prices.csv"
    row["stale"] = _is_stale(row)
    return row


def mandi_status(district: str, requested_date: str | None = None) -> dict:
    """Mandis in this synthetic data pack are closed every Sunday."""
    day = date.fromisoformat(requested_date) if requested_date else EVALUATION_NOW.date()
    return {
        "district": district,
        "date": day.isoformat(),
        "weekday": day.strftime("%A"),
        "is_open": day.weekday() != 6,
        "message": "Mandis are closed on Sundays in this dataset." if day.weekday() == 6 else "No Sunday closure applies on this date in the dataset.",
        "source": "data-pack/README.md (mandi closure rule)",
        "synthetic_data": True,
    }

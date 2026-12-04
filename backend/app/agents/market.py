from backend.app.services.data import table, feed_json


def latest_price(commodity: str, district: str | None = None) -> dict | None:
    feed = feed_json("feeds/prices_latest.json")
    records = feed.get("records", feed if isinstance(feed, list) else [])
    matches = [r for r in records if str(r.get("commodity", "")).casefold() == commodity.casefold()]
    if district:
        matches = [r for r in matches if str(r.get("district", "")).casefold() == district.casefold()]
    if matches:
        return matches[0]
    df = table("mandi_prices")
    df = df[df.commodity.astype(str).str.casefold() == commodity.casefold()]
    if district:
        df = df[df.district.astype(str).str.casefold() == district.casefold()]
    if df.empty:
        return None
    df = df.sort_values("date", ascending=False)
    return df.iloc[0].to_dict()

# Milestone 3 — Weather and Market Intelligence

## What changed

- Added `backend/app/agents/weather.py` with fixed-clock forecast lookup, district-specific feed selection, cache-TTL validation, date validation, and source provenance.
- Reworked `backend/app/agents/market.py` to map mandi names to their districts, select the newest matching record, and flag stale prices. The synthetic Erode groundnut test record is explicitly flagged stale.
- Added authenticated `POST /weather/forecast` and `POST /market/status` endpoints. Both derive the district from the authorised farmer record rather than accepting a client-supplied district.
- Routed weather and Sunday-mandi questions through `/ask` and returned source identifiers with numeric answers.
- Added tests for district-to-mandi mapping, stale price handling, Sunday closure, weather provenance, and privacy.

## Fixed evaluation clock

All date-sensitive logic uses `2026-12-01T21:30:00+05:30`, as required by the supplied synthetic data pack. This is deliberate for deterministic evaluation; it is not a live forecast or live market connection.

## Safety and limitations

All values remain synthetic. Weather and market outputs are informational only. Stale prices are returned with a warning rather than presented as current. A missing, expired, or unavailable weather feed fails closed. Demo identity headers are still not production authentication; use JWT validation and database row-level security before deployment.

## API examples

`POST /weather/forecast`

```json
{"farmer_id":"F0001","target_date":"2026-12-02"}
```

`POST /market/status`

```json
{"farmer_id":"F0001","target_date":"2026-12-06"}
```

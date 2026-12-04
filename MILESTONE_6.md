# Milestone 6 — Seven-domain orchestration

- Added deterministic first-pass intent routing for finance, schemes, supply chain and crop health, while preserving existing weather, market, orders and spray-safety paths.
- Added finance lookup for the authenticated farmer's own synthetic loan and recent ledger rows.
- Added scheme metadata and the authenticated farmer's own subsidy application status. No eligibility decision is inferred.
- Added district-scoped depot inventory and farmer-scoped storage bookings.
- Crop-health questions use manifest-aware knowledge retrieval and escalate when no sufficiently relevant guide exists.
- Added tests for all new routes and cross-farmer privacy.

All data is synthetic. This milestone does not provide real financial or agricultural advice, and it does not implement voice, translation, image diagnosis, or production authentication.

Run `pytest -q` before committing.

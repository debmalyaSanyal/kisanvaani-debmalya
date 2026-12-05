KisanVaani consolidated routing recovery patch

IMPORTANT: This patch replaces only:
- backend/app/main.py
- backend/app/agents/orchestrator.py

It does NOT change access.py, finance.py, schemes.py, supply_chain.py, retrieval.py,
or your frontend. The existing authorise_farmer_record calls remain in main.py.

Apply:
1. Extract ZIP into repository root.
2. Run this command from the repository root:
   python .\\kisanvaani_consolidated_routing_fix\\apply_patch.py
3. Run:
   python -m pytest -q

Expected checks from your current tests:
- Finance route and cross-farmer privacy work again.
- Drip subsidy route works.
- Urea depot inventory route works.
- Cold storage booking route works.
- Hindi tomato leaf symptom is crop_health.
- Hindi tomato mandi bhav is market.
- English/Hindi tomato market lookup recognises tomato.

Do NOT push unless all tests pass.

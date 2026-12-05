KisanVaani routing fix — patch 1

1. Extract this folder into your repository root (the folder containing backend/, tests/, and requirements.txt).
2. Open PowerShell in that repository root.
3. Run:
   python .\\kisanvaani_routing_fix\\apply_routing_fix.py
   python -m pytest -q

This fixes the exact bug where a general AI question mentioning weather was
incorrectly treated as a weather forecast request. It adds multi-domain
detection for general explanations and regression tests.

If tests pass, start the app:
   python -m uvicorn backend.app.main:app --reload

Open http://127.0.0.1:8000 and retry the same question.

This is the first routing correction. Full multi-agent data aggregation and
full Hindi translation are separate work and are not claimed complete.
Do not commit until the complete test suite passes.

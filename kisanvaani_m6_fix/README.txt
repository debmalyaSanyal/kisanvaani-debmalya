Milestone 6 hotfix

Fixes:
1. Ensure route-level status ("answered") is not overwritten by agent status ("available").
2. Convert pandas missing values to JSON null safely by casting frames to object before replacing NaN.
3. Apply the same safe record conversion to finance, scheme, depot inventory, and storage booking outputs.

From the repository root, run:
  python .\\kisanvaani_m6_fix\\apply_fix.py
  python -m pytest -q

Do not commit unless all tests pass.

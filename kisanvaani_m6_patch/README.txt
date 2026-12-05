KisanVaani Milestone 6 patch

1. Extract this archive into your repository root (the folder containing backend/, tests/, README.md).
2. From that repository root run:
   python .\kisanvaani_m6_patch\apply_milestone6.py
   (If you extracted the archive contents directly into the root, run: python .\apply_milestone6.py)
3. Run:
   pytest -q
4. Inspect the diff, then commit and push only if all tests pass.

This patch adds finance, schemes, supply-chain and orchestrator modules, routes these domains through /ask, and appends focused tests. Existing files are patched idempotently.

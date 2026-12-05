KisanVaani Milestone 5 patch

1. Extract this ZIP into your KisanVaani repository root (the folder containing backend/, tests/, and requirements.txt).
2. Open PowerShell in that repository root.
3. Run: python apply_milestone5.py
4. Run: python -m pytest -q
5. If tests pass, commit and push:
   git add backend/app/agents/language.py backend/app/agents/retrieval.py backend/app/main.py tests/test_api.py MILESTONE_5.md
   git commit -m "feat: add multilingual query understanding and glossary expansion"
   git push origin main

This patch does not perform machine translation. It detects the input language, expands query terms using the supplied glossary, and marks when the retrieved source is in a different language. It does not bypass safety or relevance checks.

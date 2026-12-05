KisanVaani Milestone 7 patch

1. Extract into repository root.
2. Run: python .\kisanvaani_m7_patch\apply_milestone7.py
3. Run: python -m pytest -q
4. Start: python -m uvicorn backend.app.main:app --reload
5. Open: http://127.0.0.1:8000

Uses browser Web Speech API. Chrome recognition may use an online speech service; this is not offline ASR. Backend translation is not implemented yet.

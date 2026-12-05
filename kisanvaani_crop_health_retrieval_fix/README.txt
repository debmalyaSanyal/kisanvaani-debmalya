KisanVaani crop-health retrieval safety fix

1. Extract this ZIP into your KisanVaani repository root.
2. In PowerShell, from the repository root run:
   python .\kisanvaani_crop_health_retrieval_fix\apply_crop_health_fix.py
3. Run: python -m pytest -q
4. Restart/reload the app and retry the chrysanthemum question.

Crop-health questions now retrieve only crop_health documents. If a crop is explicitly named, the guide must match that crop exactly. If no matching guide exists, KisanVaani safely escalates instead of showing an unrelated source. This patch does not invent a chrysanthemum diagnosis or treatment.

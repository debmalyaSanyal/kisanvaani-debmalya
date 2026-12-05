KisanVaani Hindi routing hotfix

1. Extract this ZIP into the repository root.
2. Run from the repository root:
   python .\kisanvaani_hindi_routing_hotfix\apply_hindi_routing_hotfix.py
3. Run tests:
   python -m pytest -q
4. Restart the API and test both examples.

Crop-health: मेरे टमाटर के पौधों की पत्तियाँ पीली हो रही हैं। इसका क्या कारण है?
Expected route: crop_health

Market: टमाटर का मंडी भाव कितना है?
Expected route: market

Changes main.py, orchestrator.py and tests/test_api.py. No disease advice is added.

KisanVaani Hindi Routing Hotfix v2

This replaces the earlier patch script. It tolerates an already-expanded orchestrator classifier and safely updates main.py routing priority.

1. Extract this ZIP into your KisanVaani repository root.
2. Run from the repository root:
   python .\kisanvaani_hindi_routing_hotfix_v2\apply_hindi_routing_hotfix.py
3. Run:
   python -m pytest -q
4. Restart the API and test:
   मेरे टमाटर के पौधों की पत्तियाँ पीली हो रही हैं। इसका क्या कारण है?
   टमाटर का मंडी भाव कितना है?

Expected: first is crop_health; second is market. Do not push until tests pass.

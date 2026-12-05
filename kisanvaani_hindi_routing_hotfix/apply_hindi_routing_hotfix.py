from pathlib import Path
import re

root = Path.cwd()
main_path = root / "backend" / "app" / "main.py"
router_path = root / "backend" / "app" / "agents" / "orchestrator.py"
test_path = root / "tests" / "test_api.py"

for p in (main_path, router_path, test_path):
    if not p.is_file():
        raise SystemExit(f"Missing {p}. Run from the KisanVaani repository root.")

main = main_path.read_text(encoding="utf-8")
router = router_path.read_text(encoding="utf-8")
tests = test_path.read_text(encoding="utf-8")

old_market = '    if any(token in lower_q for token in ["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"]):'
if old_market not in main:
    raise SystemExit("Could not locate the expected market-intent check in main.py. No files changed.")

new_market = '''    # Symptom language takes priority over crop names and market routing.
    crop_health_hints = (
        "disease", "diseases", "pest", "pests", "symptom", "symptoms",
        "leaf", "leaves", "yellowing", "spots", "wilting", "rot", "blight",
        "पत्त", "पौध", "धब्ब", "पीले", "पीली", "मुरझ", "रोग", "कीट",
        "पाने", "डाग", "पिवळ", "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "పసుపు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "மஞ்சள்",
    )
    has_crop_symptom = any(term in lower_q for term in crop_health_hints)
    intent = "crop_health" if has_crop_symptom else classify_intent(q)

    market_terms = ("price", "prices", "rate", "rates", "mandi bhav", "भाव", "कीमत", "मंडी भाव", "ధర", "விலை")
    has_market_intent = any(
        re.search(r"(?<!\\\\w)" + re.escape(term) + r"(?!\\\\w)", lower_q)
        for term in market_terms
    )
    if has_market_intent and intent != "crop_health":'''
if "import re\n" not in main:
    main = main.replace("from pathlib import Path\n", "from pathlib import Path\nimport re\n", 1)
main = main.replace(old_market, new_market, 1)

duplicate = '    intent = classify_intent(q)\n    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:'
if duplicate not in main:
    raise SystemExit("Could not locate the later intent dispatch block in main.py. No files changed.")
main = main.replace(
    duplicate,
    '    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:',
    1
)

old_crop = '    if any(x in q for x in ("disease", "pest", "symptom", "leaf", "yellow", "spots", "रोग", "कीट", "వ్యాధి", "நோய்")):\n        return "crop_health"'
new_crop = '''    if any(x in q for x in (
        "disease", "pest", "symptom", "leaf", "leaves", "yellow", "spots",
        "wilting", "curling", "rot", "blight",
        "रोग", "कीट", "पत्त", "पौध", "धब्ब", "पीले", "पीली", "मुरझ",
        "पाने", "डाग", "पिवळ",
        "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "పసుపు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "மஞ்சள்",
    )):
        return "crop_health"'''
if old_crop not in router:
    raise SystemExit("Could not locate the expected crop-health classifier block. No files changed.")
router = router.replace(old_crop, new_crop, 1)

if "test_hindi_tomato_leaf_symptoms_route_to_crop_health" not in tests:
    tests += '''

def test_hindi_tomato_leaf_symptoms_route_to_crop_health():
    from backend.app.agents.orchestrator import classify_intent

    question = "मेरे टमाटर के पौधों की पत्तियाँ पीली हो रही हैं। इसका क्या कारण है?"
    assert classify_intent(question) == "crop_health"


def test_hindi_tomato_market_price_routes_to_market():
    from backend.app.agents.orchestrator import classify_intent

    question = "टमाटर का मंडी भाव कितना है?"
    assert classify_intent(question) == "market"
'''
main_path.write_text(main, encoding="utf-8")
router_path.write_text(router, encoding="utf-8")
test_path.write_text(tests, encoding="utf-8")

print("Applied Hindi crop-health priority and safer market-intent detection.")
print("Added regression tests. Run: python -m pytest -q")

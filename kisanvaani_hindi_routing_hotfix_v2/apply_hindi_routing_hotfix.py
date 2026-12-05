from pathlib import Path
import re

root = Path.cwd()
main_path = root / "backend" / "app" / "main.py"
router_path = root / "backend" / "app" / "agents" / "orchestrator.py"
test_path = root / "tests" / "test_api.py"

for path in (main_path, router_path, test_path):
    if not path.is_file():
        raise SystemExit(f"Missing {path}. Run this script from the repository root.")

main = main_path.read_text(encoding="utf-8")
router = router_path.read_text(encoding="utf-8")
tests = test_path.read_text(encoding="utf-8")

# 1) Define symptom intent before the market-price branch. This is idempotent.
symptom_marker = "    # KisanVaani: symptom intent must take priority over commodity names."
symptom_block = '''    # KisanVaani: symptom intent must take priority over commodity names.
    crop_health_hints = (
        "disease", "diseases", "pest", "pests", "symptom", "symptoms",
        "leaf", "leaves", "yellowing", "spots", "wilting", "curling", "rot", "blight",
        "पत्त", "पौध", "धब्ब", "पीले", "पीली", "मुरझ", "रोग", "कीट",
        "पाने", "डाग", "पिवळ", "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "పసుపు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "மஞ்சள்",
    )
    has_crop_symptom = any(term in lower_q for term in crop_health_hints)
'''
if symptom_marker not in main:
    anchor = '    lower_q = q.casefold()\n'
    if anchor not in main:
        raise SystemExit("Could not find lower_q assignment in main.py. No files changed.")
    main = main.replace(anchor, anchor + "\n" + symptom_block, 1)

# 2) Market branch must not consume a symptom question just because a crop is named.
market_line = '    if any(token in lower_q for token in ["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"]):'
market_guarded = '    if not has_crop_symptom and any(token in lower_q for token in ["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"]):'
if market_line in main:
    main = main.replace(market_line, market_guarded, 1)
elif market_guarded not in main:
    # Support harmless formatting differences in this one existing branch.
    pattern = re.compile(r'(?m)^    if any\(token in lower_q for token in \["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"\]\):$')
    main, count = pattern.subn(market_guarded, main, count=1)
    if count != 1:
        raise SystemExit("Could not safely identify the market-price branch in main.py. No files changed.")

# 3) Ensure later agent dispatch uses the symptom override rather than losing it.
plain_dispatch = '    intent = classify_intent(q)\n    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:'
override_dispatch = '    intent = "crop_health" if has_crop_symptom else classify_intent(q)\n    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:'
if plain_dispatch in main:
    main = main.replace(plain_dispatch, override_dispatch, 1)
elif override_dispatch not in main:
    raise SystemExit("Could not safely identify the agent dispatch block in main.py. No files changed.")

# 4) Extend classifier symptom terms, regardless of its current previous-patch version.
if "def classify_intent" not in router:
    raise SystemExit("classify_intent() not found in orchestrator.py. No files changed.")
pattern = re.compile(
    r'(?m)^    if any\(x in q for x in \(.*?\)\):\n        return "crop_health"$',
    re.DOTALL,
)
expanded = '''    if any(x in q for x in (
        "disease", "diseases", "pest", "pests", "symptom", "symptoms",
        "leaf", "leaves", "yellow", "spots", "wilting", "curling", "rot", "blight",
        "रोग", "कीट", "पत्त", "पौध", "धब्ब", "पीले", "पीली", "मुरझ",
        "पाने", "डाग", "पिवळ",
        "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "పసుపు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "மஞ்சள்",
    )):
        return "crop_health"'''
if pattern.search(router):
    router = pattern.sub(lambda _: expanded, router, count=1)
elif not all(term in router for term in ("पत्त", "धब्ब", "மஞ்சள்", "మచ్చ")):
    raise SystemExit("Could not safely update crop-health classifier in orchestrator.py. No files changed.")

# 5) Regression tests: symptom question routes to crop health; price question remains market.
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

print("Hindi routing hotfix v2 applied.")
print("Now run: python -m pytest -q")

from pathlib import Path

ROOT = Path.cwd()
MAIN = ROOT / "backend" / "app" / "main.py"
ORCHESTRATOR = ROOT / "backend" / "app" / "agents" / "orchestrator.py"
TESTS = ROOT / "tests" / "test_api.py"

for path in (MAIN, ORCHESTRATOR, TESTS):
    if not path.exists():
        raise SystemExit(f"Missing {path.relative_to(ROOT)}. Run from repository root.")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected one {label} insertion point, found {count}. No files changed.")
    return text.replace(old, new, 1)

orch = ORCHESTRATOR.read_text(encoding="utf-8")
main = MAIN.read_text(encoding="utf-8")
tests = TESTS.read_text(encoding="utf-8")

if "def detect_domains(" not in orch:
    orch += r'''

# Multi-domain detection is separate from single-agent routing.
DOMAIN_KEYWORDS = {
    "crop_health": ("crop health", "plant health", "disease", "pest", "leaf", "leaves", "yellowing", "spots", "फसल स्वास्थ्य", "फसल रोग", "పంట ఆరోగ్యం", "பயிர் நோய்"),
    "weather": ("weather", "forecast", "rain", "rainfall", "temperature", "humidity", "मौसम", "बारिश", "हवामान", "पाऊस", "వాతావరణం", "వర్షం", "வானிலை", "மழை"),
    "market": ("market price", "market prices", "mandi", "commodity price", "crop price", "selling price", "भाव", "कीमत", "मंडी", "ధర", "விலை"),
    "inputs": ("fertilizer", "fertiliser", "seed", "urea", "dap", "spray", "pesticide", "खाद", "बीज", "ఎరువు", "உரம்"),
    "finance": ("loan", "credit", "interest", "repayment", "कर्ज", "ब्याज", "రుణం", "கடன்"),
    "schemes": ("scheme", "subsidy", "insurance", "kcc", "योजना", "अनुदान", "பயிர் காப்பீடு"),
    "supply_chain": ("depot", "inventory", "stock", "storage", "warehouse", "delivery", "गोदाम"),
}

def detect_domains(question: str) -> list[str]:
    q = str(question or "").casefold()
    return [domain for domain, words in DOMAIN_KEYWORDS.items() if any(word in q for word in words)]

def is_general_ai_question(question: str) -> bool:
    q = f" {str(question or '').casefold()} "
    asks_about_ai = any(term in q for term in ("artificial intelligence", " ai ", "how can ai", "how does ai", "how can technology", "technology help"))
    asks_for_explanation = any(term in q for term in ("how can", "how does", "explain", "help farmers", "better decisions", "what are the benefits"))
    return asks_about_ai and asks_for_explanation
'''

main = replace_once(
    main,
    "from backend.app.agents.orchestrator import classify_intent",
    "from backend.app.agents.orchestrator import classify_intent, detect_domains, is_general_ai_question",
    "orchestrator import",
)

anchor = "    farmer_id = payload.farmer_id\n    lower_q = q.casefold()\n"
insertion = '''    farmer_id = payload.farmer_id
    lower_q = q.casefold()

    # General educational questions must not be hijacked by a domain keyword.
    if is_general_ai_question(q):
        domains = detect_domains(q)
        explanations = {
            "crop_health": "Crop health: analyse plant or leaf photos and symptom reports to flag possible problems for expert review.",
            "weather": "Weather: summarise local forecasts and warn about rain, heat or wind that may affect farm operations.",
            "market": "Market prices: compare dated mandi prices and show their source and freshness before a farmer decides where to sell.",
            "inputs": "Inputs: check product information and screen risky chemical questions; never invent a dose or approve an unsafe spray.",
            "finance": "Finance: explain a farmer's own recorded loan and ledger information, with privacy controls.",
            "schemes": "Schemes: find cooperative scheme documents and show application records without guessing eligibility.",
            "supply_chain": "Supply chain: check district depot stock, storage and delivery records, while warning that snapshots need confirmation.",
        }
        selected = [explanations[d] for d in domains if d in explanations]
        if not selected:
            selected = [
                "It can answer common questions using verified cooperative records and documents.",
                "It can ask follow-up questions when details are missing and refer uncertain or high-risk cases to a human expert.",
            ]
        answer = "AI can help farmers make better-informed decisions by organising useful information, not by replacing local experts. " + " ".join(selected)
        answer += " It should show where information came from, how recent it is, protect each farmer's records, and escalate uncertain or safety-critical questions."
        return {
            "status": "answered_with_explanation",
            "answer": answer,
            "domains_detected": domains,
            "sources": ["KisanVaani agent capability design"],
            "synthetic_data_notice": "This explains the demo system's intended capabilities; it does not claim every capability is fully implemented.",
        }
'''
main = replace_once(main, anchor, insertion, "early general-AI routing")

tests_addition = '''

# Routing regression tests: general questions must not be hijacked by keywords.
def test_general_ai_question_mentioning_weather_and_market_is_not_weather_forecast():
    response = ask(
        "How can artificial intelligence help farmers make better decisions about crop health, weather condition and market prices?",
        "F0001", "F0001",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered_with_explanation"
    assert "Forecast for" not in body["answer"]
    assert set(body["domains_detected"]) >= {"crop_health", "weather", "market"}
    assert "crop health" in body["answer"].casefold()
    assert "market prices" in body["answer"].casefold()


def test_general_ai_explanation_does_not_require_domain_specific_forecast():
    response = ask("How can AI help farmers improve their decisions?", "F0001", "F0001")
    assert response.status_code == 200
    assert response.json()["status"] == "answered_with_explanation"


def test_weather_only_question_still_uses_weather_agent():
    response = ask("What is the weather forecast?", "F0001", "F0001")
    assert response.status_code == 200
    assert response.json()["status"] == "answered"
    assert response.json()["sources"] == ["feeds/weather/indore.json"]
'''
if "test_general_ai_question_mentioning_weather_and_market_is_not_weather_forecast" not in tests:
    tests += tests_addition

# Write only after validating all insertion points.
ORCHESTRATOR.write_text(orch, encoding="utf-8")
MAIN.write_text(main, encoding="utf-8")
TESTS.write_text(tests, encoding="utf-8")
print("Routing fix applied. Added 3 regression tests.")
print("Next: python -m pytest -q")

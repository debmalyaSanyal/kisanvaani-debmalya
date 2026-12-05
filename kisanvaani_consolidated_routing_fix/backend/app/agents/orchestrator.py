from __future__ import annotations


def classify_intent(question: str) -> str:
    """Deterministic first-pass router for the seven KisanVaani domains."""
    q = str(question or "").casefold()

    # Symptom language has priority over commodity names and market keywords.
    if any(x in q for x in (
        "disease", "diseases", "pest", "pests", "symptom", "symptoms",
        "leaf", "leaves", "yellow", "spots", "wilting", "curling", "rot", "blight",
        "रोग", "कीट", "लक्षण", "पत्त", "पौध", "धब्ब", "दाग", "पीले", "पीली",
        "पीलापन", "मुरझ", "फफूंद", "सड़न", "सूखना",
        "पाने", "डाग", "पिवळ",
        "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "మచ్చలు", "పసుపు", "తెగులు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "புள்ளிகள்", "மஞ்சள்",
    )):
        return "crop_health"

    if any(x in q for x in ("weather", "forecast", "rain", "temperature", "मौसम", "बारिश", "हवामान", "पाऊस", "వాతావరణం", "వర్షం", "வானிலை", "மழை")):
        return "weather"

    if any(x in q for x in ("sunday", "रविवार", "ஞாயிறு", "ఆదివారం")):
        return "market_calendar"

    if any(x in q for x in (
        "price", "prices", "rate", "rates", "mandi", "market price",
        "भाव", "कीमत", "मंडी", "ధర", "விலை",
    )):
        return "market"

    if any(x in q for x in (
        "loan", "interest", "repayment", "outstanding", "ledger", "balance",
        "kcc", "कर्ज", "ऋण", "ब्याज", "खाता", "శకం", "రుణం", "கடன்",
    )):
        return "finance"

    if any(x in q for x in (
        "scheme", "subsidy", "drip", "sprinkler", "insurance", "claim",
        "योजना", "अनुदान", "बीमा", "विमा", "పథకం", "மானியம்",
    )):
        return "schemes"

    if any(x in q for x in (
        "inventory", "stock", "available", "depot", "fertilizer", "fertiliser",
        "urea", "dap", "seed", "cold storage", "storage booking", "storage",
        "गोदाम", "खत", "उर्वरक", "खाद", "बीज", "साठवण",
        "ఎరువు", "உரம்",
    )):
        return "supply_chain"

    if any(x in q for x in ("order", "delivery", "ऑर्डर", "डिलीवरी", "ఆర్డర్", "ஆர்டர்")):
        return "supply_chain"

    return "unknown"


DOMAIN_KEYWORDS = {
    "crop_health": (
        "crop health", "plant health", "disease", "pest", "leaf", "leaves",
        "yellowing", "spot", "spots", "फसल स्वास्थ्य", "फसल रोग", "रोग",
        "कीट", "लक्षण", "पत्तियों", "धब्बे", "दाग", "మచ్చలు", "இலைகள்",
        "புள்ளிகள்", "పంట ఆరోగ్యం", "பயிர் நோய்",
    ),
    "weather": (
        "weather", "forecast", "rain", "rainfall", "temperature", "humidity",
        "मौसम", "बारिश", "हवामान", "पाऊस", "వాతావరణం", "వర్షం", "வானிலை", "மழை",
    ),
    "market": (
        "market price", "market prices", "mandi", "commodity price",
        "crop price", "selling price", "भाव", "कीमत", "मंडी", "ధర", "விலை",
    ),
    "inputs": (
        "fertilizer", "fertiliser", "seed", "urea", "dap", "spray",
        "pesticide", "खाद", "बीज", "ఎరువు", "உரம்",
    ),
    "finance": (
        "loan", "credit", "interest", "repayment", "कर्ज", "ब्याज", "రుణం", "கடன்",
    ),
    "schemes": (
        "scheme", "subsidy", "insurance", "kcc", "योजना", "अनुदान",
        "பயிர் காப்பீடு",
    ),
    "supply_chain": (
        "depot", "inventory", "stock", "storage", "warehouse", "delivery", "गोदाम",
    ),
}


def detect_domains(question: str) -> list[str]:
    q = str(question or "").casefold()
    return [
        domain for domain, words in DOMAIN_KEYWORDS.items()
        if any(word in q for word in words)
    ]


def is_general_ai_question(question: str) -> bool:
    q = f" {str(question or '').casefold()} "
    asks_about_ai = any(term in q for term in (
        "artificial intelligence", " ai ", "how can ai", "how does ai",
        "how can technology", "technology help",
    ))
    asks_for_explanation = any(term in q for term in (
        "how can", "how does", "explain", "help farmers",
        "better decisions", "what are the benefits",
    ))
    return asks_about_ai and asks_for_explanation

from __future__ import annotations


def classify_intent(question: str) -> str:
    """Small, auditable first-pass router; uncertain questions stay with fallback."""
    q = question.casefold()
    if any(x in q for x in ("weather", "forecast", "rain", "temperature", "मौसम", "बारिश", "हवामान", "వాతావరణం", "வானிலை")):
        return "weather"
    if any(x in q for x in ("sunday", "रविवार", "ஞாயிறு", "ఆదివారం")):
        return "market_calendar"
    if any(x in q for x in ("price", "rate", "mandi bhav", "भाव", "कीमत", "ధర", "விலை")):
        return "market"
    if any(x in q for x in ("loan", "interest", "repayment", "outstanding", "ledger", "balance", "कर्ज", "ब्याज", "క్రెడిట్", "கடன்")):
        return "finance"
    if any(x in q for x in ("scheme", "subsidy", "drip", "sprinkler", "insurance", "claim", "kcc", "योजना", "अनुदान", "बीमा", "विमा", "పథకం", "மானியம்")):
        return "schemes"
    if any(x in q for x in ("inventory", "stock", "available", "depot", "fertilizer", "urea", "dap", "seed", "cold storage", "storage booking", "गोदाम", "खत", "ఎరువు", "உரம்")):
        return "supply_chain"
    if any(x in q for x in ("disease", "pest", "symptom", "leaf", "yellow", "spots", "रोग", "कीट", "వ్యాధి", "நோய்")):
        return "crop_health"
    if any(x in q for x in ("order", "delivery", "ऑर्डर", "डिलीवरी", "ఆర్డర్", "ஆர்டர்")):
        return "supply_chain"
    return "unknown"

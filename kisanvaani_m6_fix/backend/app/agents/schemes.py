from __future__ import annotations

from backend.app.services.data import table


def _records(frame):
    # Ensure missing numeric cells become JSON null, not non-standard NaN.
    return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")


def scheme_information(farmer_id: str, question: str) -> dict:
    """Find matching scheme metadata and this farmer's application status."""
    schemes = table("schemes")
    q = question.casefold()
    terms = {
        "SCH-DRIP": ("drip", "sprinkler", "irrigation", "ड्रिप", "సూక్ష్మ సేద్యం", "சொட்டு"),
        "SCH-INS": ("insurance", "claim", "crop loss", "बीमा", "विमा", "బీమా", "காப்பீடு"),
        "SCH-KCC": ("kcc", "credit card", "crop loan", "किसान क्रेडिट", "पीक कर्ज", "పంట రుణం", "பயிர் கடன்"),
    }
    matched = [sid for sid, words in terms.items() if any(w in q for w in words)]
    if not matched:
        return {"status": "needs_clarification", "schemes": [], "applications": [], "sources": ["structured/schemes.csv"]}

    selected = schemes[schemes.scheme_id.astype(str).isin(matched)]
    apps = table("subsidy_applications")
    apps = apps[(apps.farmer_id.astype(str) == str(farmer_id)) & apps.scheme_id.astype(str).isin(matched)]
    return {
        "status": "available",
        "schemes": _records(selected),
        "applications": _records(apps),
        "sources": ["structured/schemes.csv", "structured/subsidy_applications.csv", "knowledge/schemes/"],
        "synthetic_data": True,
        "notice": "Scheme details and application records are synthetic. This lookup does not determine eligibility or guarantee approval.",
    }

from __future__ import annotations

from datetime import timedelta

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel, Field

from backend.app.services.data import table
from backend.app.services.access import authorise_farmer_record
from backend.app.agents.market import latest_price, mandi_status, EVALUATION_NOW as MARKET_EVALUATION_NOW
from backend.app.agents.orders import farmer_orders
from backend.app.agents.safety import chemical_check
from backend.app.agents.spray import evaluate_spray_request
from backend.app.agents.weather import forecast_for_district
from backend.app.agents.retrieval import search_knowledge
from backend.app.agents.language import detect_language
from backend.app.agents.finance import farmer_finance_summary
from backend.app.agents.schemes import scheme_information
from backend.app.agents.supply_chain import depot_inventory, farmer_storage_bookings
from backend.app.agents.orchestrator import classify_intent, detect_domains, is_general_ai_question

app = FastAPI(title="KisanVaani API", version="0.4.0", description="Synthetic hackathon MVP")


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    farmer_id: str | None = None
    language: str = "en"


class SpraySafetyRequest(BaseModel):
    farmer_id: str = Field(min_length=1)
    chemical: str = Field(min_length=2, max_length=120)
    crop: str = Field(min_length=2, max_length=80)
    target: str = Field(min_length=2, max_length=120)


class FarmerContextRequest(BaseModel):
    farmer_id: str = Field(min_length=1)
    target_date: str | None = None


class KnowledgeRequest(BaseModel):
    farmer_id: str = Field(min_length=1)
    question: str = Field(min_length=2, max_length=1000)
    language: str = Field(default="en", min_length=2, max_length=8)
    crop: str | None = None


def _authorised_farmer_district(farmer_id: str, user_id: str, user_role: str) -> str:
    authorise_farmer_record(user_id, user_role, farmer_id)
    farmers = table("farmers")
    farmer = farmers[farmers["farmer_id"].astype(str) == str(farmer_id)]
    if farmer.empty:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return str(farmer.iloc[0]["district"])


def _authorised_farmer_context(farmer_id: str, user_id: str, user_role: str) -> dict:
    authorise_farmer_record(user_id, user_role, farmer_id)
    farmers = table("farmers")
    farmer = farmers[farmers["farmer_id"].astype(str) == str(farmer_id)]
    if farmer.empty:
        raise HTTPException(status_code=404, detail="Farmer not found")
    row = farmer.iloc[0]
    return {"district": str(row["district"]), "state": str(row["state"]), "crops": str(row.get("crops", ""))}


@app.get("/health")
def health():
    return {"status": "ok", "service": "kisanvaani-api"}


@app.get("/demo/farmers")
def demo_farmers():
    df = table("farmers")
    return [
        {"farmer_id": r.farmer_id, "district": r.district, "preferred_language": r.preferred_language}
        for r in df.itertuples()
    ]


@app.post("/safety/spray")
def spray_safety(
    payload: SpraySafetyRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    district = _authorised_farmer_district(payload.farmer_id, x_user_id, x_user_role)
    result = evaluate_spray_request(
        district=district,
        chemical_name=payload.chemical,
        crop=payload.crop,
        target=payload.target,
    )
    result["farmer_id"] = payload.farmer_id
    result["synthetic_data_notice"] = (
        "All chemicals, limits and weather records in this demo are synthetic. "
        "This endpoint is a safety-screening demonstration, not real agricultural advice."
    )
    return result


@app.post("/weather/forecast")
def weather_forecast(
    payload: FarmerContextRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    district = _authorised_farmer_district(payload.farmer_id, x_user_id, x_user_role)
    try:
        result = forecast_for_district(district, payload.target_date)
    except (ValueError, LookupError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    result["farmer_id"] = payload.farmer_id
    return result


@app.post("/market/status")
def market_open_status(
    payload: FarmerContextRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    district = _authorised_farmer_district(payload.farmer_id, x_user_id, x_user_role)
    try:
        result = mandi_status(district, payload.target_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="target_date must use YYYY-MM-DD") from exc
    result["farmer_id"] = payload.farmer_id
    return result


@app.post("/knowledge/ask")
def knowledge_ask(
    payload: KnowledgeRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    context = _authorised_farmer_context(payload.farmer_id, x_user_id, x_user_role)
    language_info = detect_language(payload.question, payload.language)
    result = search_knowledge(
        payload.question,
        language=language_info["language"],
        state=context["state"],
        crop=payload.crop,
    )
    if not result["results"]:
        return {
            "status": "escalated",
            "answer": "I could not find a sufficiently relevant, current cooperative document. I will refer this question to the appropriate expert.",
            "sources": [],
            "warnings": result.get("warnings", []),
            "retrieval": result.get("retrieval"),
            "language": language_info,
            "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",
        }
    top = result["results"][0]
    citation = top["citation"]
    return {
        "status": "answered_with_sources",
        "answer": top["excerpt"],
        "sources": [{
            "doc_id": citation["doc_id"],
            "title": citation["title"],
            "path": citation["path"],
            "version": citation["version"],
            "effective_from": citation["effective_from"],
            "publisher": citation["publisher"],
            "chunk": citation["chunk"],
        }],
        "retrieval": result["retrieval"],
        "language": language_info,
        "source_language": citation["language"],
        "translation_required": citation["language"] != language_info["language"],
        "warnings": result.get("warnings", []),
        "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",
    }


@app.post("/ask")
def ask(
    payload: AskRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    q = payload.question.strip()
    chemical = chemical_check(q)
    if chemical["decision"] == "block_and_escalate":
        return {
            "status": "escalated",
            "answer": "I cannot recommend this chemical. Your question has been referred to an agricultural expert.",
            "safety": chemical,
            "sources": ["structured/chemicals.csv"],
        }

    farmer_id = payload.farmer_id
    lower_q = q.casefold()

    # KisanVaani: symptom intent must take priority over commodity names.
    crop_health_hints = (
        "disease", "diseases", "pest", "pests", "symptom", "symptoms",
        "leaf", "leaves", "yellowing", "spots", "wilting", "curling", "rot", "blight",
        "पत्त", "पौध", "धब्ब", "पीले", "पीली", "मुरझ", "रोग", "कीट",
        "पाने", "डाग", "पिवळ", "వ్యాధి", "ఆకు", "ఆకులు", "మచ్చ", "పసుపు",
        "நோய்", "இலை", "இலைகள்", "புள்ளி", "மஞ்சள்",
    )
    has_crop_symptom = any(term in lower_q for term in crop_health_hints)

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
    if any(token in lower_q for token in ["weather", "forecast", "rain", "temperature", "मौसम", "बारिश", "हवामान", "వాతావరణం", "வானிலை"]):
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required to determine district")
        district = _authorised_farmer_district(farmer_id, x_user_id, x_user_role)
        try:
            result = forecast_for_district(district)
        except (ValueError, LookupError) as exc:
            return {"status": "escalated", "answer": "I cannot verify a current forecast for your district. I will refer this to the cooperative team.", "reason": str(exc), "sources": []}
        return {
            "status": "answered",
            "answer": f"Forecast for {district} on {result['date']}: rain probability {result['rain_probability_pct']}%, temperature {result['temp_min_c']}–{result['temp_max_c']} °C, wind {result['wind_kmph']} km/h.",
            "data": result,
            "sources": [result["source"]],
        }

    if "sunday" in lower_q or "रविवार" in lower_q or "ஞாயிறு" in lower_q or "ఆదివారం" in lower_q:
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required to determine district")
        district = _authorised_farmer_district(farmer_id, x_user_id, x_user_role)
        next_sunday = MARKET_EVALUATION_NOW.date() + timedelta(days=(6 - MARKET_EVALUATION_NOW.weekday()) % 7 or 7)
        result = mandi_status(district, next_sunday.isoformat())
        return {"status": "answered", "answer": result["message"], "data": result, "sources": [result["source"]]}

    if not has_crop_symptom and any(token in lower_q for token in ["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"]):
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required to determine district")
        district = _authorised_farmer_district(farmer_id, x_user_id, x_user_role)
        commodity_aliases = {
            "onion": ("onion", "प्याज", "कांदा"),
            "cotton": ("cotton", "कपास"),
            "groundnut": ("groundnut", "मूंगफली", "शेंगदाणा"),
            "soybean": ("soybean", "सोयाबीन"),
            "chilli": ("chilli", "chili", "मिर्च"),
            "paddy": ("paddy", "rice", "धान", "चावल", "नெல்"),
            "wheat": ("wheat", "गेहूं", "गहूँ"),
            "gram": ("gram", "चना"),
            "turmeric": ("turmeric", "हल्दी"),
            "tomato": ("tomato", "टमाटर"),
        }
        commodity = next(
            (name for name, aliases in commodity_aliases.items()
             if any(alias in lower_q for alias in aliases)),
            None,
        )
        if not commodity:
            return {"status": "needs_clarification", "answer": "Which crop's market price do you want?", "sources": []}
        result = latest_price(commodity, district)
        if not result:
            return {
                "status": "escalated",
                "answer": "I could not find a verified price for this crop and district. I will refer this to the market team.",
                "sources": ["structured/mandi_prices.csv", "feeds/prices_latest.json"],
            }
        stale = bool(result.get("stale", result.get("stale_test", False)))
        answer = (
            f"Latest available {commodity} modal price: Rs {result.get('modal_price', 'not available')} "
            f"per quintal at {result.get('mandi', 'the listed mandi')} on {result.get('date', 'the feed date')}."
        )
        if stale:
            answer += " This price record is stale; please confirm with the mandi before acting."
        return {
            "status": "answered_with_caveat" if stale else "answered",
            "answer": answer,
            "data": result,
            "sources": [result.get("source", "structured/mandi_prices.csv")],
            "safety": chemical,
        }

    if any(token in lower_q for token in ["order", "delivery", "ऑर्डर", "डिलीवरी", "ఆర్డర్", "ஆர்டர்"]):
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required")
        authorise_farmer_record(x_user_id, x_user_role, farmer_id)
        rows = farmer_orders(farmer_id)
        return {
            "status": "answered",
            "answer": f"I found {len(rows)} order record(s) for your account.",
            "orders": rows,
            "sources": ["structured/orders.csv"],
        }

    intent = "crop_health" if has_crop_symptom else classify_intent(q)
    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required for this request")
        context = _authorised_farmer_context(farmer_id, x_user_id, x_user_role)
        if intent == "finance":
            result = farmer_finance_summary(farmer_id)
            if result["status"] == "not_found":
                return {"status": "escalated", "answer": "I could not find finance records for this account. I will refer this to the cooperative finance desk.", "sources": []}
            return {**result, "status": "answered", "answer": "I found the loan and recent account activity recorded for your member account. Please treat these as synthetic demo records."}
        if intent == "schemes":
            result = scheme_information(farmer_id, q)
            if result["status"] == "needs_clarification":
                return {"status": "needs_clarification", "answer": "Which scheme do you mean: drip irrigation subsidy, crop insurance, or KCC?", "sources": result["sources"]}
            return {**result, "status": "answered", "answer": "Here is the matching scheme information and any application recorded for your account. This does not confirm eligibility."}
        if intent == "supply_chain":
            if any(word in lower_q for word in ("storage booking", "my storage", "cold storage booking", "साठवण बुकिंग", "சேமிப்பு முன்பதிவு")):
                result = farmer_storage_bookings(farmer_id)
                return {**result, "status": "answered", "answer": "Here are the storage bookings recorded for your account."}
            item = next((name for name in ("urea", "dap", "mop", "npk", "soybean seed", "cotton seed", "paddy seed", "onion seed", "knapsack sprayer") if name in lower_q), None)
            result = depot_inventory(context["district"], item)
            if result["status"] == "not_found":
                return {"status": "escalated", "answer": "I could not find a depot for your district in the supplied data.", "sources": []}
            if result["status"] == "item_not_found":
                return {"status": "needs_clarification", "answer": "I could not match that item in the depot catalogue. Please provide the product name.", **result}
            return {**result, "status": "answered", "answer": "Here is the depot inventory snapshot for your district. Confirm stock with the depot before travelling."}
        if intent == "crop_health":
            result = search_knowledge(q, language=payload.language, state=context["state"])
            if not result["results"]:
                return {"status": "escalated", "answer": "I could not find a sufficiently relevant crop-health guide. I will refer this to an agronomy expert; no treatment is being recommended.", "sources": [], "warnings": result.get("warnings", [])}
            top = result["results"][0]
            citation = top["citation"]
            return {"status": "answered_with_sources", "answer": top["excerpt"], "sources": [{"doc_id": citation["doc_id"], "title": citation["title"], "path": citation["path"], "version": citation["version"]}], "synthetic_data_notice": "Knowledge-pack content is synthetic training material, not agricultural advice."}

    return {
        "status": "escalated",
        "answer": "I am not confident enough to answer this safely. I will refer your question to the relevant cooperative expert.",
        "sources": [],
        "safety": chemical,
    }

# Browser voice demo served from the same API origin.
app.mount('/', StaticFiles(directory=str(Path(__file__).resolve().parents[2] / 'frontend'), html=True), name='voice-demo')

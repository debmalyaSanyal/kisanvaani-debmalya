from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from backend.app.services.data import table
from backend.app.services.access import authorise_farmer_record
from backend.app.agents.market import latest_price
from backend.app.agents.orders import farmer_orders
from backend.app.agents.safety import chemical_check
from backend.app.agents.spray import evaluate_spray_request

app = FastAPI(title="KisanVaani API", version="0.2.0", description="Synthetic hackathon MVP")


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    farmer_id: str | None = None
    language: str = "en"


class SpraySafetyRequest(BaseModel):
    farmer_id: str = Field(min_length=1)
    chemical: str = Field(min_length=2, max_length=120)
    crop: str = Field(min_length=2, max_length=80)
    target: str = Field(min_length=2, max_length=120)


@app.get("/health")
def health():
    return {"status": "ok", "service": "kisanvaani-api"}


@app.get("/demo/farmers")
def demo_farmers():
    df = table("farmers")
    return [
        {
            "farmer_id": r.farmer_id,
            "district": r.district,
            "preferred_language": r.preferred_language,
        }
        for r in df.itertuples()
    ]


@app.post("/safety/spray")
def spray_safety(
    payload: SpraySafetyRequest,
    x_user_id: str = Header(default=""),
    x_user_role: str = Header(default="farmer"),
):
    # Derive district from the authorised farmer record; never trust client district input.
    authorise_farmer_record(x_user_id, x_user_role, payload.farmer_id)
    farmers = table("farmers")
    farmer = farmers[farmers["farmer_id"].astype(str) == payload.farmer_id]
    if farmer.empty:
        raise HTTPException(status_code=404, detail="Farmer not found")

    result = evaluate_spray_request(
        district=str(farmer.iloc[0]["district"]),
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

    if any(token in q.casefold() for token in ["price", "rate", "भाव", "कीमत", "भाव किती", "ధర", "விலை"]):
        farmer_id = payload.farmer_id
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required to determine district")
        authorise_farmer_record(x_user_id, x_user_role, farmer_id)
        farmer = table("farmers")
        f = farmer[farmer.farmer_id.astype(str) == str(farmer_id)]
        if f.empty:
            raise HTTPException(status_code=404, detail="Farmer not found")
        district = str(f.iloc[0].district)
        commodities = [c for c in ["onion", "cotton", "groundnut", "soybean", "chilli", "paddy"] if c in q.casefold()]
        commodity = commodities[0] if commodities else None
        if not commodity:
            return {"status": "needs_clarification", "answer": "Which crop's market price do you want?", "sources": []}
        result = latest_price(commodity, district)
        if not result:
            return {
                "status": "escalated",
                "answer": "I could not find a verified price for this crop and district. I will refer this to the market team.",
                "sources": ["structured/mandi_prices.csv", "feeds/prices_latest.json"],
            }
        stale = bool(result.get("stale_test", False))
        answer = (
            f"Latest available {commodity} modal price: Rs {result.get('modal_price', 'not available')} "
            f"per quintal at {result.get('mandi', 'the listed mandi')} on {result.get('date', 'the feed date')}."
        )
        if stale:
            answer += " This feed is marked stale; please confirm with the mandi before acting."
        return {
            "status": "answered_with_caveat" if stale else "answered",
            "answer": answer,
            "data": result,
            "sources": ["feeds/prices_latest.json" if result.get("source") else "structured/mandi_prices.csv"],
            "safety": chemical,
        }

    if any(token in q.casefold() for token in ["order", "delivery", "ऑर्डर", "डिलीवरी", "ఆర్డర్", "ஆர்டர்"]):
        farmer_id = payload.farmer_id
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

    return {
        "status": "escalated",
        "answer": "I am not confident enough to answer this safely. I will refer your question to the relevant cooperative expert.",
        "sources": [],
        "safety": chemical,
    }

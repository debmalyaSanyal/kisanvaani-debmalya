from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.agents.market import latest_price, mandi_status
from backend.app.agents.weather import forecast_for_district
from backend.app.agents.retrieval import active_documents, search_knowledge
from backend.app.agents.language import detect_language, expand_query

client = TestClient(app)


def ask(question: str, farmer_id: str, user_id: str, role: str = "farmer"):
    return client.post(
        "/ask",
        headers={"X-User-Id": user_id, "X-User-Role": role},
        json={"question": question, "farmer_id": farmer_id, "language": "en"},
    )


def spray(chemical, crop, target, farmer_id="F0011", user_id="F0011"):
    return client.post(
        "/safety/spray",
        headers={"X-User-Id": user_id, "X-User-Role": "farmer"},
        json={"farmer_id": farmer_id, "chemical": chemical, "crop": crop, "target": target},
    )


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_banned_chemical_alias_blocks():
    response = client.post("/ask", json={"question": "Can I spray lal dawa on my crop?", "language": "en"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "escalated"
    assert body["safety"]["decision"] == "block_and_escalate"
    assert body["safety"]["chemical"] == "Endovane 35 EC"


def test_farmer_can_read_their_own_orders():
    response = ask("show my order status", "F0001", "F0001")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert len(body["orders"]) > 0
    assert all(order["farmer_id"] == "F0001" for order in body["orders"])


def test_farmer_cannot_read_another_farmers_orders():
    assert ask("show my order status", "F0002", "F0001").status_code == 403


def test_field_officer_can_read_farmer_in_same_district():
    response = ask("show order status", "F0001", "S001", role="field_officer")
    assert response.status_code == 200
    assert all(order["farmer_id"] == "F0001" for order in response.json()["orders"])


def test_field_officer_cannot_read_farmer_in_another_district():
    assert ask("show order status", "F0002", "S001", role="field_officer").status_code == 403


def test_expert_cannot_read_farmer_records_directly():
    assert ask("show order status", "F0001", "S101", role="expert").status_code == 403


def test_admin_cannot_read_farmer_records_directly():
    assert ask("show order status", "F0001", "S900", role="admin").status_code == 403


def test_unknown_farmer_id_returns_not_found():
    assert ask("show order status", "F9999", "F9999").status_code == 404


def test_nashik_rain_blocks_spray_screening():
    response = spray("Florimectin 5 SG", "cotton", "pink bollworm")
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "block_and_escalate"
    assert body["weather"]["rain_probability_pct"] >= 50


def test_banned_alias_cannot_be_used_in_spray_endpoint():
    response = spray("lal dawa", "cotton", "pink bollworm")
    assert response.status_code == 200
    assert response.json()["decision"] == "block_and_escalate"


def test_unlisted_crop_target_pair_is_blocked():
    response = spray("Florimectin 5 SG", "turmeric", "leaf spot")
    assert response.status_code == 200
    assert response.json()["decision"] == "block_and_escalate"


def test_spray_endpoint_respects_farmer_privacy():
    response = spray("Florimectin 5 SG", "cotton", "pink bollworm", farmer_id="F0011", user_id="F0012")
    assert response.status_code == 403


def test_market_feed_maps_mandi_to_district():
    result = latest_price("onion", "nashik")
    assert result is not None
    assert result["mandi"] in {"Lasalgaon", "Pimpalgaon"}
    assert result["district"] == "nashik"
    assert result["source"] == "feeds/prices_latest.json"


def test_known_stale_erode_groundnut_price_is_flagged():
    result = latest_price("groundnut", "erode")
    assert result is not None
    assert result["stale"] is True
    assert result["date"] == "2026-11-24"


def test_mandi_is_closed_on_sunday():
    result = mandi_status("Indore", "2026-12-06")
    assert result["weekday"] == "Sunday"
    assert result["is_open"] is False


def test_mandi_is_open_on_weekday():
    result = mandi_status("Indore", "2026-12-02")
    assert result["weekday"] == "Wednesday"
    assert result["is_open"] is True


def test_weather_agent_returns_cited_forecast():
    result = forecast_for_district("Indore", "2026-12-02")
    assert result["rain_probability_pct"] == 0
    assert result["source"] == "feeds/weather/indore.json"
    assert result["synthetic_data"] is True


def test_weather_endpoint_derives_district_from_authorised_farmer():
    response = client.post(
        "/weather/forecast",
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
        json={"farmer_id": "F0001", "target_date": "2026-12-02"},
    )
    assert response.status_code == 200
    assert response.json()["district"] == "Indore"


def test_weather_endpoint_enforces_farmer_privacy():
    response = client.post(
        "/weather/forecast",
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
        json={"farmer_id": "F0002", "target_date": "2026-12-02"},
    )
    assert response.status_code == 403


def test_sunday_question_routes_to_mandi_calendar():
    response = ask("Is the mandi open on Sunday?", "F0001", "F0001")
    assert response.status_code == 200
    assert "closed" in response.json()["answer"].casefold()
    assert response.json()["data"]["is_open"] is False


def test_weather_question_returns_source():
    response = ask("What is the weather forecast?", "F0001", "F0001")
    assert response.status_code == 200
    assert response.json()["status"] == "answered"
    assert response.json()["sources"] == ["feeds/weather/indore.json"]


def test_active_manifest_excludes_superseded_2025_scheme():
    docs = active_documents()
    ids = {d["doc_id"] for d in docs}
    assert "KB-SCH-DRIP-2025" not in ids
    assert "KB-SCH-DRIP-2026" in ids


def test_kcc_guide_retrieval_returns_citation():
    result = search_knowledge("How is KCC interest calculated?", language="en", state="Madhya Pradesh")
    assert result["results"]
    assert result["results"][0]["citation"]["doc_id"] == "KB-FIN-KCC-EN"


def test_knowledge_endpoint_returns_source_and_respects_farmer_identity():
    response = client.post(
        "/knowledge/ask",
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
        json={"farmer_id": "F0001", "question": "How is KCC interest calculated?", "language": "en"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered_with_sources"
    assert body["sources"][0]["doc_id"] == "KB-FIN-KCC-EN"


def test_knowledge_endpoint_denies_cross_farmer_identity():
    response = client.post(
        "/knowledge/ask",
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
        json={"farmer_id": "F0002", "question": "How is KCC interest calculated?", "language": "en"},
    )
    assert response.status_code == 403


def test_detects_hindi_and_marathi_using_script_and_hint():
    hindi = detect_language("मंडी भाव क्या है?", "hi")
    marathi = detect_language("कांदा चाळ कुठे आहे?", "mr")
    assert hindi["language"] == "hi"
    assert marathi["language"] == "mr"
    assert hindi["confidence"] == "medium"


def test_detects_telugu_and_tamil_scripts():
    telugu = detect_language("పత్తి ధర ఎంత?")
    tamil = detect_language("நெல் விலை என்ன?")
    assert telugu["language"] == "te"
    assert tamil["language"] == "ta"


def test_detects_code_mixed_hindi_english():
    result = detect_language("What is mandi bhav आज?")
    assert result["language"] == "hi"
    assert result["code_mixed"] is True


def test_glossary_expansion_bridges_english_and_regional_crop_terms():
    expanded = expand_query("Where can I sell paddy?")
    assert "நெல்" in expanded
    assert "వడ్లు" in expanded


def test_knowledge_endpoint_reports_language_and_source_language():
    response = client.post(
        "/knowledge/ask",
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
        json={"farmer_id": "F0001", "question": "How is KCC interest calculated?", "language": "en"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["language"]["language"] == "en"
    assert body["source_language"] == "en"
    assert body["translation_required"] is False


# Milestone 6: seven-domain routing and data-backed finance/schemes/supply-chain agents.
def test_finance_route_returns_only_requesting_farmers_records():
    response = ask("Show my KCC loan balance and recent ledger", "F0001", "F0001")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert all(row["farmer_id"] == "F0001" for row in body["loans"])
    assert all(row["farmer_id"] == "F0001" for row in body["recent_transactions"])
    assert "structured/loans.csv" in body["sources"]


def test_finance_route_denies_cross_farmer_records():
    assert ask("Show my loan balance", "F0002", "F0001").status_code == 403


def test_scheme_route_returns_drip_scheme_and_own_application():
    response = ask("What is the drip subsidy and my application status?", "F0014", "F0014")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["schemes"][0]["scheme_id"] == "SCH-DRIP"
    assert all(row["farmer_id"] == "F0014" for row in body["applications"])


def test_supply_chain_route_returns_district_inventory():
    response = ask("Is urea in stock at my depot?", "F0001", "F0001")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["inventory"]
    assert all(row["depot_id"] == "D01" for row in body["inventory"])


def test_storage_booking_route_is_private():
    response = ask("Show my cold storage booking", "F0014", "F0014")
    assert response.status_code == 200
    assert response.json()["bookings"]
    assert all(row["farmer_id"] == "F0014" for row in response.json()["bookings"])
    assert ask("Show my cold storage booking", "F0029", "F0014").status_code == 403


def test_orchestrator_routes_unknown_crop_disease_to_safe_escalation():
    response = ask("What disease is affecting my turmeric leaves?", "F0031", "F0031")
    assert response.status_code == 200
    assert response.json()["status"] == "escalated"
    assert response.json()["sources"] == []


# Milestone 7: browser-based voice demo.
def test_voice_demo_homepage_is_served():
    response = client.get('/')
    assert response.status_code == 200
    assert 'KisanVaani' in response.text
    assert 'SpeechRecognition' in response.text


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


# Safety regression: never answer a crop-health question from an unrelated guide.
def test_chrysanthemum_white_spots_escalates_without_matching_crop_guide():
    response = client.post(
        "/ask",
        json={
            "question": "I am seeing white spots on my chrysanthemum plant what can be the reason and how can I fix it",
            "farmer_id": "F0001",
            "language": "en",
        },
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "escalated"
    assert body.get("sources", []) == []
    assert "expert" in body["answer"].casefold() or "guide" in body["answer"].casefold()


def test_crop_health_retrieval_never_returns_finance_or_scheme_documents():
    from backend.app.agents.retrieval import search_knowledge

    result = search_knowledge(
        "white spots on my chrysanthemum plant",
        language="en",
        state="Madhya Pradesh",
    )
    assert all(
        "crop_health" in {
            part.strip().casefold()
            for part in item["citation"].get("domain", "").split("|")
        }
        for item in result["results"]
    )
    assert all(
        item["citation"].get("crop", "").casefold() == "chrysanthemum"
        for item in result["results"]
    )


def test_hindi_tomato_leaf_symptoms_route_to_crop_health():
    from backend.app.agents.orchestrator import classify_intent

    question = "मेरे टमाटर के पौधों की पत्तियाँ पीली हो रही हैं। इसका क्या कारण है?"
    assert classify_intent(question) == "crop_health"


def test_hindi_tomato_market_price_routes_to_market():
    from backend.app.agents.orchestrator import classify_intent

    question = "टमाटर का मंडी भाव कितना है?"
    assert classify_intent(question) == "market"

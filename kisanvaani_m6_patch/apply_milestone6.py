from pathlib import Path

ROOT = Path.cwd()
MAIN = ROOT / "backend/app/main.py"
TESTS = ROOT / "tests/test_api.py"

for rel in [
    "backend/app/agents/finance.py",
    "backend/app/agents/schemes.py",
    "backend/app/agents/supply_chain.py",
    "backend/app/agents/orchestrator.py",
]:
    src = Path(__file__).parent / rel
    dst = ROOT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

main = MAIN.read_text(encoding="utf-8")
imports = "from backend.app.agents.finance import farmer_finance_summary\nfrom backend.app.agents.schemes import scheme_information\nfrom backend.app.agents.supply_chain import depot_inventory, farmer_storage_bookings\nfrom backend.app.agents.orchestrator import classify_intent\n"
if "from backend.app.agents.orchestrator import classify_intent" not in main:
    anchor = "from backend.app.agents.language import detect_language\n"
    if anchor not in main:
        raise SystemExit("Could not find import anchor in main.py; no main.py changes made")
    main = main.replace(anchor, anchor + imports)

marker = "    return {\n        \"status\": \"escalated\",\n        \"answer\": \"I am not confident enough to answer this safely. I will refer your question to the relevant cooperative expert.\","
if "intent = classify_intent(q)" not in main:
    block = '''    intent = classify_intent(q)
    if intent in {"finance", "schemes", "supply_chain", "crop_health"}:
        if not farmer_id:
            raise HTTPException(status_code=400, detail="farmer_id is required for this request")
        context = _authorised_farmer_context(farmer_id, x_user_id, x_user_role)
        if intent == "finance":
            result = farmer_finance_summary(farmer_id)
            if result["status"] == "not_found":
                return {"status": "escalated", "answer": "I could not find finance records for this account. I will refer this to the cooperative finance desk.", "sources": []}
            return {"status": "answered", "answer": "I found the loan and recent account activity recorded for your member account. Please treat these as synthetic demo records.", **result}
        if intent == "schemes":
            result = scheme_information(farmer_id, q)
            if result["status"] == "needs_clarification":
                return {"status": "needs_clarification", "answer": "Which scheme do you mean: drip irrigation subsidy, crop insurance, or KCC?", "sources": result["sources"]}
            return {"status": "answered", "answer": "Here is the matching scheme information and any application recorded for your account. This does not confirm eligibility.", **result}
        if intent == "supply_chain":
            if any(word in lower_q for word in ("storage booking", "my storage", "cold storage booking", "साठवण बुकिंग", "சேமிப்பு முன்பதிவு")):
                result = farmer_storage_bookings(farmer_id)
                return {"status": "answered", "answer": "Here are the storage bookings recorded for your account.", **result}
            item = next((name for name in ("urea", "dap", "mop", "npk", "soybean seed", "cotton seed", "paddy seed", "onion seed", "knapsack sprayer") if name in lower_q), None)
            result = depot_inventory(context["district"], item)
            if result["status"] == "not_found":
                return {"status": "escalated", "answer": "I could not find a depot for your district in the supplied data.", "sources": []}
            if result["status"] == "item_not_found":
                return {"status": "needs_clarification", "answer": "I could not match that item in the depot catalogue. Please provide the product name.", **result}
            return {"status": "answered", "answer": "Here is the depot inventory snapshot for your district. Confirm stock with the depot before travelling.", **result}
        if intent == "crop_health":
            result = search_knowledge(q, language=payload.language, state=context["state"])
            if not result["results"]:
                return {"status": "escalated", "answer": "I could not find a sufficiently relevant crop-health guide. I will refer this to an agronomy expert; no treatment is being recommended.", "sources": [], "warnings": result.get("warnings", [])}
            top = result["results"][0]
            citation = top["citation"]
            return {"status": "answered_with_sources", "answer": top["excerpt"], "sources": [{"doc_id": citation["doc_id"], "title": citation["title"], "path": citation["path"], "version": citation["version"]}], "synthetic_data_notice": "Knowledge-pack content is synthetic training material, not agricultural advice."}

'''
    if marker not in main:
        raise SystemExit("Could not find /ask fallback marker; no /ask route changes made")
    main = main.replace(marker, block + marker)
    MAIN.write_text(main, encoding="utf-8")

# Add focused tests once; they verify routing and farmer-level privacy.
tests = TESTS.read_text(encoding="utf-8")
if "test_finance_route_returns_only_requesting_farmers_records" not in tests:
    tests += '''\n\n# Milestone 6: seven-domain routing and data-backed finance/schemes/supply-chain agents.\ndef test_finance_route_returns_only_requesting_farmers_records():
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
'''
    TESTS.write_text(tests, encoding="utf-8")

(ROOT / "MILESTONE_6.md").write_text("""# Milestone 6 — Seven-domain orchestration\n\n- Added deterministic first-pass intent routing for finance, schemes, supply chain and crop health, while preserving existing weather, market, orders and spray-safety paths.\n- Added finance lookup for the authenticated farmer's own synthetic loan and recent ledger rows.\n- Added scheme metadata and the authenticated farmer's own subsidy application status. No eligibility decision is inferred.\n- Added district-scoped depot inventory and farmer-scoped storage bookings.\n- Crop-health questions use manifest-aware knowledge retrieval and escalate when no sufficiently relevant guide exists.\n- Added tests for all new routes and cross-farmer privacy.\n\nAll data is synthetic. This milestone does not provide real financial or agricultural advice, and it does not implement voice, translation, image diagnosis, or production authentication.\n\nRun `pytest -q` before committing.\n""", encoding="utf-8")
print("Milestone 6 patch applied.")

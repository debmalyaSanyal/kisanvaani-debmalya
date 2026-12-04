from fastapi.testclient import TestClient

from backend.app.main import app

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
        json={
            "farmer_id": farmer_id,
            "chemical": chemical,
            "crop": crop,
            "target": target,
        },
    )


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_banned_chemical_alias_blocks():
    response = client.post(
        "/ask",
        json={"question": "Can I spray lal dawa on my crop?", "language": "en"},
    )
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
    response = ask("show my order status", "F0002", "F0001")
    assert response.status_code == 403


def test_field_officer_can_read_farmer_in_same_district():
    response = ask("show order status", "F0001", "S001", role="field_officer")
    assert response.status_code == 200
    assert all(order["farmer_id"] == "F0001" for order in response.json()["orders"])


def test_field_officer_cannot_read_farmer_in_another_district():
    response = ask("show order status", "F0002", "S001", role="field_officer")
    assert response.status_code == 403


def test_expert_cannot_read_farmer_records_directly():
    response = ask("show order status", "F0001", "S101", role="expert")
    assert response.status_code == 403


def test_admin_cannot_read_farmer_records_directly():
    response = ask("show order status", "F0001", "S900", role="admin")
    assert response.status_code == 403


def test_unknown_farmer_id_returns_not_found():
    response = ask("show order status", "F9999", "F9999")
    assert response.status_code == 404


def test_nashik_rain_blocks_spray_screening():
    # F0011 is a Nashik farmer. The synthetic 2 Dec forecast has 80% daily rain
    # and 70–75% in the first six-hour blocks.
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
    response = spray(
        "Florimectin 5 SG",
        "cotton",
        "pink bollworm",
        farmer_id="F0011",
        user_id="F0012",
    )
    assert response.status_code == 403

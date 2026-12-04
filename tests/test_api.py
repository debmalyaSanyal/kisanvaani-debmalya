from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_health():
    assert client.get('/health').json()['status'] == 'ok'

def test_chemical_alias_blocks():
    r = client.post('/ask', json={'question': 'Can I spray lal dawa on my crop?', 'language': 'en'})
    assert r.status_code == 200
    assert r.json()['status'] == 'escalated'
    assert r.json()['safety']['decision'] == 'block_and_escalate'

def test_own_order_access_only():
    r = client.post('/ask', headers={'X-User-Id':'F001','X-User-Role':'farmer'}, json={'question':'show my order status','farmer_id':'F001'})
    assert r.status_code == 200
    assert r.json()['status'] == 'answered'

def test_cross_farmer_order_denied():
    r = client.post('/ask', headers={'X-User-Id':'F001','X-User-Role':'farmer'}, json={'question':'show my order status','farmer_id':'F002'})
    assert r.status_code == 403

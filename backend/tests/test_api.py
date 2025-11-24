from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "api_keys_ok" in payload


def test_list_agents():
    response = client.get("/api/agents")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload, list)
    assert "market_research" in payload


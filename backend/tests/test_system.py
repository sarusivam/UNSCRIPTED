from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_system_status():
    response = client.get("/api/system/status")

    assert response.status_code == 200
    assert response.json()["backend"] == "online"


def test_supported_movements():
    data = client.get("/api/system/status").json()

    assert "squat" in data["supported_movements"]


def test_adaption_disabled(monkeypatch):
    monkeypatch.setenv("ADAPTION_ENABLED", "false")

    data = client.get("/api/system/status").json()

    assert data["services"]["adaption"]["enabled"] is False


def test_credentials_not_exposed(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-secret-123")

    response = client.get("/api/system/status")

    assert "test-secret-123" not in response.text
    assert response.json()["services"]["gemini"]["configured"]


def test_capabilities():
    data = client.get("/api/system/status").json()

    assert data["capabilities"]["live_telemetry"] is True
    assert data["capabilities"]["frame_audit"] is False
    assert data["capabilities"]["clinical_validation"] is False

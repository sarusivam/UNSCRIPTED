from fastapi.testclient import TestClient
from app.main import app
from datetime import datetime, timezone

client = TestClient(app)


def start_session():
    response = client.post("/api/session/start", json={
        "movement_type": "squat",
        "camera_view": "front",
        "voice_enabled": False,
        "frame_upload_consent": False
    })

    assert response.status_code == 200
    return response.json()["session_id"]


def make_telemetry(session_id, rep_id=1):
    return {
        "schema_version": "1.0",
        "session_id": session_id,
        "event_id": f"event_{rep_id}",
        "rep_id": rep_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "movement_type": "squat",
        "knee_valgus_deg": 5.0,
        "lr_weight_split": 50.0,
        "tracking_confidence": 0.95
    }


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_session_creation():
    session_id = start_session()
    assert session_id


def test_five_rep_session():
    session_id = start_session()

    for rep in range(1, 6):
        response = client.post(
            "/api/analyze",
            json=make_telemetry(session_id, rep)
        )
        assert response.status_code == 200
        assert response.json()["rep_id"] == rep

    response = client.post(
        f"/api/session/{session_id}/end"
    )

    assert response.status_code == 200
    assert response.json()["rep_count"] == 5
    assert response.json()["status"] == "completed"


def test_invalid_session():
    response = client.post(
        "/api/analyze",
        json=make_telemetry("invalid_session")
    )
    assert response.status_code == 404


def test_low_confidence():
    session_id = start_session()
    payload = make_telemetry(session_id)
    payload["tracking_confidence"] = 0.2

    response = client.post("/api/analyze", json=payload)

    assert response.status_code == 200
    assert response.json()["risk_level"] == "UNAVAILABLE"


def test_duplicate_event():
    session_id = start_session()
    payload = make_telemetry(session_id)

    first = client.post("/api/analyze", json=payload)
    second = client.post("/api/analyze", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()

    session = client.get(f"/api/session/{session_id}")
    assert len(session.json()["events"]) == 1


def test_completed_session():
    session_id = start_session()

    client.post(f"/api/session/{session_id}/end")

    response = client.post(
        "/api/analyze",
        json=make_telemetry(session_id)
    )

    assert response.status_code == 409


def test_websocket():
    session_id = start_session()

    with client.websocket_connect("/ws/live") as ws:
        ws.send_json(make_telemetry(session_id))
        response = ws.receive_json()

        assert response["session_id"] == session_id
        assert response["rep_id"] == 1


def test_invalid_telemetry():
    session_id = start_session()
    payload = make_telemetry(session_id)
    payload["tracking_confidence"] = 2.0

    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 422

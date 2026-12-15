from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)


def test_gemini_audit_success():
    with patch(
        "app.routes.ai.generate_explanation",
        return_value="Five repetitions recorded."
    ):
        response = client.post(
            "/api/ai/demo-audit",
            json={"fixture": "standard"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "gemini"
    assert data["status"] == "generated"
    assert data["synthetic_demo"] is True
    assert data["metrics"]["rep_count"] == 5


def test_gemini_fallback():
    with patch(
        "app.routes.ai.generate_explanation",
        side_effect=RuntimeError("Provider unavailable")
    ):
        response = client.post(
            "/api/ai/demo-audit",
            json={"fixture": "standard"}
        )

    assert response.status_code == 200
    assert response.json()["source"] == "local_fallback"
    assert response.json()["status"] == "fallback"


def test_low_confidence_audit():
    with patch(
        "app.routes.ai.generate_explanation",
        side_effect=RuntimeError("Provider unavailable")
    ):
        response = client.post(
            "/api/ai/demo-audit",
            json={"fixture": "low_confidence"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["metrics"]["valid_rep_count"] == 0
    assert data["metrics"]["average_knee_valgus_deg"] is None


def test_invalid_audit_fixture():
    response = client.post(
        "/api/ai/demo-audit",
        json={"fixture": "invalid"}
    )

    assert response.status_code == 422


def test_voice_success():
    with patch(
        "app.routes.ai.get_audio_url",
        return_value="/audio/test.mp3"
    ):
        response = client.post(
            "/api/ai/voice",
            json={"cue": "Session completed."}
        )

    assert response.status_code == 200
    assert response.json()["source"] == "elevenlabs"
    assert response.json()["audio_url"] == "/audio/test.mp3"


def test_voice_fallback():
    with patch(
        "app.routes.ai.get_audio_url",
        return_value=None
    ):
        response = client.post(
            "/api/ai/voice",
            json={"cue": "Session completed."}
        )

    assert response.status_code == 200
    assert response.json()["source"] == "browser_fallback"
    assert response.json()["audio_url"] is None


def test_invalid_voice_cue():
    response = client.post(
        "/api/ai/voice",
        json={"cue": "Unapproved message"}
    )

    assert response.status_code == 422


def test_audio_cache_reuse(tmp_path):
    with patch(
        "app.services.audio_cache.CACHE_DIR",
        tmp_path
    ):
        with patch(
            "app.services.audio_cache.generate_voice",
            return_value=b"mock-audio"
        ) as provider:

            from app.services.audio_cache import get_audio_url

            first = get_audio_url("Session completed.")
            second = get_audio_url("Session completed.")

            assert first is not None
            assert first == second
            assert provider.call_count == 1


def test_audio_provider_failure(tmp_path):
    with patch(
        "app.services.audio_cache.CACHE_DIR",
        tmp_path
    ):
        with patch(
            "app.services.audio_cache.generate_voice",
            side_effect=RuntimeError("Provider unavailable")
        ):
            from app.services.audio_cache import get_audio_url

            assert get_audio_url("Session completed.") is None

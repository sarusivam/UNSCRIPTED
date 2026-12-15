import pytest

from datetime import datetime, timezone
from pydantic import ValidationError

from app.models.schemas import Telemetry
from app.services.adaption_service import (
    is_enabled,
    build_model_input,
    parse_model_response,
    mock_inference
)


def sample_telemetry():
    return Telemetry(
        session_id="test_session",
        event_id="test_event",
        rep_id=1,
        timestamp=datetime.now(timezone.utc),
        movement_type="squat",
        knee_valgus_deg=6.2,
        lr_weight_split=52.0,
        tracking_confidence=0.95
    )


def test_adaption_disabled(monkeypatch):
    monkeypatch.setenv("ADAPTION_ENABLED", "false")
    assert is_enabled() is False


def test_adaption_enabled(monkeypatch):
    monkeypatch.setenv("ADAPTION_ENABLED", "true")
    assert is_enabled() is True


def test_model_input():
    result = build_model_input(sample_telemetry())

    assert result["movement_type"] == "squat"
    assert result["knee_valgus_deg"] == 6.2
    assert result["lr_weight_split"] == 52.0


def test_missing_metric_preserved():
    result = build_model_input(sample_telemetry())

    assert result["hip_deceleration_stiffness"] is None


def test_private_identifiers_excluded():
    result = build_model_input(sample_telemetry())

    assert "session_id" not in result
    assert "event_id" not in result
    assert "timestamp" not in result


def test_valid_model_response():
    result = parse_model_response(
        '{"risk_level":"LOW",'
        '"fault_class":"synthetic_test",'
        '"spoken_cue":"Repetition recorded."}'
    )

    assert result.risk_level == "LOW"


def test_invalid_risk_level():
    with pytest.raises(ValidationError):
        parse_model_response(
            '{"risk_level":"UNKNOWN",'
            '"fault_class":"test",'
            '"spoken_cue":"Test"}'
        )


def test_missing_response_field():
    with pytest.raises(ValidationError):
        parse_model_response('{"risk_level":"LOW"}')


def test_malformed_json():
    with pytest.raises(ValueError):
        parse_model_response("invalid json")


def test_unexpected_response_field():
    with pytest.raises(ValidationError):
        parse_model_response(
            '{"risk_level":"LOW",'
            '"fault_class":"test",'
            '"spoken_cue":"Test",'
            '"unexpected":true}'
        )


def test_mock_inference():
    result = mock_inference()

    assert result.fault_class == "synthetic_test"
    assert result.spoken_cue == "Repetition recorded."

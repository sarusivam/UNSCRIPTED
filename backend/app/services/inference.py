from time import perf_counter
from app.models.schemas import RiskResponse


def analyze_telemetry(telemetry):
    start = perf_counter()

    if telemetry.tracking_confidence < 0.7:
        level = "UNAVAILABLE"
        fault = "low_tracking_confidence"
        cue = "Tracking unavailable. Check camera framing."
        source = "unavailable"
    else:
        level = "UNAVAILABLE"
        fault = "model_not_connected"
        cue = "Telemetry received. Model feedback is not yet available."
        source = "mock"

    return RiskResponse(
        session_id=telemetry.session_id,
        event_id=telemetry.event_id,
        rep_id=telemetry.rep_id,
        risk_level=level,
        fault_class=fault,
        cue=cue,
        confidence=None,
        latency_ms=round((perf_counter() - start) * 1000, 3),
        source=source
    )

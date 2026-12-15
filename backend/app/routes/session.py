from fastapi import APIRouter, HTTPException
from app.models.schemas import SessionStart, Telemetry, RiskResponse
from app.services.session_manager import (
    create_session,
    get_session,
    record_event,
    end_session,
    get_history
)
from app.services.inference import analyze_telemetry

router = APIRouter(prefix="/api")


@router.post("/session/start")
def start(config: SessionStart):
    session = create_session(config)

    return {
        "schema_version": "1.0",
        "session_id": session["session_id"],
        "status": session["status"],
        "started_at": session["started_at"]
    }


@router.post("/analyze", response_model=RiskResponse)
def analyze(telemetry: Telemetry):
    session = get_session(telemetry.session_id)

    if session is None:
        raise HTTPException(404, "Session not found")

    if session["status"] != "active":
        raise HTTPException(409, "Session is not active")

    if telemetry.event_id in session["events"]:
        return session["events"][telemetry.event_id]["result"]

    result = analyze_telemetry(telemetry)

    record_event(telemetry.session_id, telemetry, result)

    return result


@router.post("/session/{session_id}/end")
def finish(session_id: str):
    session = get_session(session_id)

    if session is None:
        raise HTTPException(404, "Session not found")

    if session["status"] == "active":
        session = end_session(session_id)

    return {
        "session_id": session_id,
        "status": session["status"],
        "rep_count": session["rep_count"],
        "total_events": len(session["events"]),
        "analysis_status": "model_unavailable"
    }


@router.get("/session/{session_id}")
def details(session_id: str):
    session = get_session(session_id)

    if session is None:
        raise HTTPException(404, "Session not found")

    return session


@router.get("/history")
def history():
    records = get_history()

    return {
        "schema_version": "1.0",
        "total_sessions": len(records),
        "sessions": records
    }

from uuid import uuid4
from datetime import datetime, timezone

sessions = {}


def create_session(config):
    session_id = str(uuid4())

    session = {
        "session_id": session_id,
        "status": "active",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "config": config.model_dump(),
        "events": {},
        "rep_count": 0
    }

    sessions[session_id] = session
    return session


def get_session(session_id):
    return sessions.get(session_id)


def record_event(session_id, telemetry, result):
    session = sessions[session_id]

    session["events"][telemetry.event_id] = {
        "telemetry": telemetry.model_dump(mode="json"),
        "result": result.model_dump()
    }

    session["rep_count"] = max(
        session["rep_count"],
        telemetry.rep_id
    )


def end_session(session_id):
    session = sessions.get(session_id)

    if session is None:
        return None

    session["status"] = "completed"
    session["ended_at"] = datetime.now(timezone.utc).isoformat()

    return session

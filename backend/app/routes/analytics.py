from fastapi import APIRouter, HTTPException

from app.services.session_manager import get_session
from app.services.analytics import generate_progress
from app.services.report import generate_report

router = APIRouter(prefix="/api")


@router.get("/progress")
def progress():
    return generate_progress()


@router.get("/session/{session_id}/report")
def report(session_id: str):
    session = get_session(session_id)

    if session is None:
        raise HTTPException(404, "Session not found")

    if session["status"] != "completed":
        raise HTTPException(409, "Session is not completed")

    return generate_report(session)

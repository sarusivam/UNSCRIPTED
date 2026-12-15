from fastapi import APIRouter
from pydantic import BaseModel
from typing import Literal
from time import perf_counter

from app.services.gemini_service import generate_explanation
from app.services.audio_cache import get_audio_url

router = APIRouter(prefix="/api/ai", tags=["AI Services"])


class DemoAuditRequest(BaseModel):
    fixture: Literal["standard", "low_confidence"] = "standard"


class VoiceRequest(BaseModel):
    cue: Literal[
        "Tracking unavailable. Check camera framing.",
        "Session completed.",
        "Repetition recorded.",
        "Movement feedback is available.",
        "Model feedback is currently unavailable."
    ]


@router.post("/demo-audit")
def demo_audit(request: DemoAuditRequest):
    start = perf_counter()

    metrics = {
        "rep_count": 5,
        "valid_rep_count": 5,
        "average_knee_valgus_deg": 6.2,
        "peak_knee_valgus_deg": 9.1,
        "average_balance_deviation_pp": 3.5,
        "average_tracking_confidence": 0.94
    }

    if request.fixture == "low_confidence":
        metrics.update({
            "valid_rep_count": 0,
            "average_knee_valgus_deg": None,
            "peak_knee_valgus_deg": None,
            "average_balance_deviation_pp": None,
            "average_tracking_confidence": 0.42
        })

    try:
        explanation = generate_explanation(metrics)
        source = "gemini"
        status = "generated"

    except Exception:
        explanation = (
            "The demo contains five recorded repetitions. "
            "Measurements are descriptive camera estimates."
            if metrics["valid_rep_count"] > 0
            else "Tracking confidence was insufficient for analysis."
        )
        source = "local_fallback"
        status = "fallback"

    return {
        "schema_version": "1.0",
        "status": status,
        "source": source,
        "synthetic_demo": True,
        "metrics": metrics,
        "explanation": explanation,
        "latency_ms": round(
            (perf_counter() - start) * 1000, 2
        ),
        "disclaimer": (
            "Experimental movement feedback, "
            "not a medical assessment."
        )
    }


@router.post("/voice")
def voice(request: VoiceRequest):
    start = perf_counter()

    audio_url = get_audio_url(request.cue)

    return {
        "schema_version": "1.0",
        "cue": request.cue,
        "audio_url": audio_url,
        "source": (
            "elevenlabs" if audio_url
            else "browser_fallback"
        ),
        "latency_ms": round(
            (perf_counter() - start) * 1000, 2
        )
    }

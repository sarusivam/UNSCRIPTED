import os
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/system/status")
def system_status():
    return {
        "schema_version": "1.0",
        "backend": "online",
        "services": {
            "gemini": {
                "configured": bool(os.getenv("GEMINI_API_KEY")),
                "mode": "synthetic_demo"
            },
            "elevenlabs": {
                "configured": bool(
                    os.getenv("ELEVENLABS_API_KEY")
                    and os.getenv("ELEVENLABS_VOICE_ID")
                ),
                "cache_enabled": True
            },
            "adaption": {
                "enabled": os.getenv(
                    "ADAPTION_ENABLED", "false"
                ).lower() == "true",
                "integration_status": "pending"
            }
        },
        "capabilities": {
            "live_telemetry": True,
            "session_history": True,
            "progress_analytics": True,
            "session_reports": True,
            "voice_feedback": True,
            "frame_audit": False,
            "clinical_validation": False
        },
        "supported_movements": ["squat"],
        "supported_camera_views": ["front"]
    }

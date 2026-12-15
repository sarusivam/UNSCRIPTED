from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class SessionStart(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    movement_type: Literal["squat"] = "squat"
    camera_view: Literal["front"] = "front"
    voice_enabled: bool = False
    frame_upload_consent: bool = False


class Telemetry(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    session_id: str
    event_id: str
    rep_id: int = Field(ge=1)
    timestamp: datetime

    movement_type: Literal["squat"] = "squat"

    knee_valgus_deg: float | None = None
    lr_weight_split: float | None = Field(
        default=None, ge=0, le=100
    )
    hip_deceleration_stiffness: float | None = None

    tracking_confidence: float = Field(ge=0, le=1)

    unavailable_reasons: dict[str, str] = Field(
        default_factory=dict
    )


class RiskResponse(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    session_id: str
    event_id: str
    rep_id: int

    risk_level: Literal[
        "LOW", "MODERATE", "HIGH", "UNAVAILABLE"
    ]

    fault_class: str
    cue: str
    confidence: float | None = Field(
        default=None, ge=0, le=1
    )

    latency_ms: float = Field(ge=0)
    source: Literal["adaption", "mock", "unavailable"]

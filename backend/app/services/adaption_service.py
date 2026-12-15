import json
import os

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from app.models.schemas import Telemetry


class AdaptionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: Literal["LOW", "MODERATE", "HIGH"]
    fault_class: str = Field(min_length=1, max_length=100)
    spoken_cue: str = Field(min_length=1, max_length=200)


def is_enabled() -> bool:
    return os.getenv(
        "ADAPTION_ENABLED", "false"
    ).lower() == "true"


def build_model_input(telemetry: Telemetry) -> dict:
    return {
        "movement_type": telemetry.movement_type,
        "knee_valgus_deg": telemetry.knee_valgus_deg,
        "lr_weight_split": telemetry.lr_weight_split,
        "hip_deceleration_stiffness":
            telemetry.hip_deceleration_stiffness
    }


def parse_model_response(content: str) -> AdaptionOutput:
    data = json.loads(content)
    return AdaptionOutput.model_validate(data)


def mock_inference() -> AdaptionOutput:
    return parse_model_response(
        json.dumps({
            "risk_level": "LOW",
            "fault_class": "synthetic_test",
            "spoken_cue": "Repetition recorded."
        })
    )

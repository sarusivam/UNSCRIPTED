from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

TARGET_REPS = 5
SCHEMA_VERSION = 1
Mode = Literal["camera", "fixture"]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SessionStart(Payload):
    mode: Mode


class WeightSplit(Payload):
    left: float = Field(strict=True, ge=0, le=100)
    right: float = Field(strict=True, ge=0, le=100)

    @model_validator(mode="after")
    def check_total(self) -> Self:
        if abs(self.left + self.right - 100) > 0.01:
            raise ValueError("Left and right percentages must sum to 100.")
        return self


class Measurements(Payload):
    knee_valgus_deg: float | None = Field(strict=True, ge=-180, le=180)
    lr_weight_split: WeightSplit | None
    hip_deceleration_stiffness: None
    unavailable_reasons: dict[
        Literal["knee_valgus_deg", "lr_weight_split", "hip_deceleration_stiffness"], Reason
    ]

    @model_validator(mode="after")
    def check_unavailable_reasons(self) -> Self:
        for metric in ("knee_valgus_deg", "lr_weight_split", "hip_deceleration_stiffness"):
            if (getattr(self, metric) is None) != (metric in self.unavailable_reasons):
                raise ValueError(f"Provide a reason for {metric} exactly when its value is null.")
        return self


class RepEvent(Payload):
    type: Literal["rep"]
    schema_version: int = Field(strict=True, ge=SCHEMA_VERSION, le=SCHEMA_VERSION)
    session_id: UUID
    event_id: UUID
    rep_index: int = Field(strict=True, ge=1, le=TARGET_REPS)
    movement_type: Literal["squat"]
    timestamp: AwareDatetime
    confidence: float = Field(strict=True, ge=0, le=1)
    measurements: Measurements


def fixture_feedback(event: RepEvent) -> tuple[str, str]:
    angle = event.measurements.knee_valgus_deg
    split = event.measurements.lr_weight_split
    if angle is not None and angle >= 15:
        return "HIGH", "Keep your knees in line with your toes as you stand."
    if split is not None and abs(split.left - 50) >= 10:
        return "HIGH", "Push evenly through both feet as you stand."
    if angle is not None and angle >= 8:
        return "MODERATE", "Guide your knees over your toes on the next rep."
    if split is not None and abs(split.left - 50) >= 5:
        return "MODERATE", "Keep your weight centered between both feet."
    if angle is None or split is None:
        return "LOW", "Keep the next rep slow and controlled."
    return "LOW", "Keep that steady tempo and even foot pressure."

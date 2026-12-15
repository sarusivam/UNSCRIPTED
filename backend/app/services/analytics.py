from statistics import mean
from app.services.session_manager import get_session, get_history


def average(values):
    return round(mean(values), 2) if values else None


def session_metrics(session):
    knee_angles = []
    balance_deviations = []
    confidence_values = []
    valid_reps = set()

    for event in session["events"].values():
        telemetry = event["telemetry"]

        confidence = telemetry.get("tracking_confidence", 0)
        confidence_values.append(confidence)

        if confidence < 0.7:
            continue

        valid_reps.add(telemetry["rep_id"])

        knee = telemetry.get("knee_valgus_deg")
        balance = telemetry.get("lr_weight_split")

        if knee is not None:
            knee_angles.append(knee)

        if balance is not None:
            balance_deviations.append(abs(balance - 50))

    return {
        "session_id": session["session_id"],
        "rep_count": session["rep_count"],
        "valid_rep_count": len(valid_reps),
        "average_knee_valgus_deg": average(knee_angles),
        "peak_knee_valgus_deg": (
            max(knee_angles) if knee_angles else None
        ),
        "average_balance_deviation_pp": average(
            balance_deviations
        ),
        "average_tracking_confidence": average(
            confidence_values
        ),
        "valid_knee_samples": len(knee_angles),
        "valid_balance_samples": len(balance_deviations)
    }


def generate_progress():
    history = get_history()
    records = []

    for item in reversed(history):
        session = get_session(item["session_id"])

        if session is not None:
            metrics = session_metrics(session)
            metrics["started_at"] = session["started_at"]
            records.append(metrics)

    return {
        "schema_version": "1.0",
        "total_sessions": len(records),
        "total_reps": sum(
            row["rep_count"] for row in records
        ),
        "sessions": records,
        "analysis_type": "descriptive_movement_metrics"
    }

from app.services.analytics import session_metrics


def generate_report(session):
    metrics = session_metrics(session)

    observations = []

    if metrics["valid_rep_count"] == 0:
        observations.append(
            "No repetitions with sufficient tracking confidence."
        )

    if metrics["average_knee_valgus_deg"] is not None:
        observations.append(
            "Knee alignment measurements were recorded."
        )

    if metrics["average_balance_deviation_pp"] is not None:
        observations.append(
            "Camera-derived balance proxy was recorded."
        )

    return {
        "schema_version": "1.0",
        "session_id": session["session_id"],
        "movement_type": session["config"]["movement_type"],
        "status": session["status"],
        "rep_count": session["rep_count"],
        "metrics": metrics,
        "summary": (
            f"Session recorded {session['rep_count']} repetitions."
        ),
        "observations": observations,
        "recommendations": [],
        "audio_url": None,
        "analysis_status": "telemetry_only",
        "source": "local_analytics",
        "disclaimer": (
            "Camera-derived movement estimates, "
            "not a medical assessment."
        )
    }

import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def generate_explanation(metrics: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("Gemini not configured")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=int(os.getenv("GEMINI_TIMEOUT_MS", "10000"))
        )
    )

    allowed_fields = [
        "rep_count",
        "valid_rep_count",
        "average_knee_valgus_deg",
        "peak_knee_valgus_deg",
        "average_balance_deviation_pp",
        "average_tracking_confidence"
    ]

    data = {
        key: metrics.get(key)
        for key in allowed_fields
    }

    prompt = """
You are KineticGuard's movement data explainer.

Summarize the following synthetic demo measurements
in simple language, using at most 80 words.

Rules:
- Explain only recorded measurements.
- Do not diagnose injuries or predict injury risk.
- Do not prescribe exercises or treatment.
- Balance is a camera-derived proxy, not measured weight.
- Acknowledge missing or uncertain measurements.

Measurements:
""" + json.dumps(data)

    response = client.models.generate_content(
        model=os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        ),
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("Empty Gemini response")

    return response.text.strip()


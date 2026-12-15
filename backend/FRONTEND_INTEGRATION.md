# KineticGuard Backend Integration

## Start Backend

python -m uvicorn app.main:app --reload

Base URL: http://localhost:8000
Swagger: http://localhost:8000/docs
WebSocket: ws://localhost:8000/ws/live

## Session Workflow

1. GET /api/system/status
2. POST /api/session/start
3. Connect WebSocket /ws/live
4. Send per-repetition telemetry
5. Receive analysis response
6. POST /api/ai/voice (optional)
7. POST /api/session/{session_id}/end
8. GET /api/session/{session_id}/report
9. GET /api/history
10. GET /api/progress

## Session Start Payload

{
  "movement_type": "squat",
  "camera_view": "front",
  "voice_enabled": false,
  "frame_upload_consent": false
}

## Telemetry Payload

{
  "schema_version": "1.0",
  "session_id": "SESSION_ID",
  "event_id": "event_1",
  "rep_id": 1,
  "timestamp": "2026-12-15T05:00:00Z",
  "movement_type": "squat",
  "knee_valgus_deg": 6.2,
  "lr_weight_split": 52.0,
  "hip_deceleration_stiffness": null,
  "tracking_confidence": 0.95,
  "unavailable_reasons": {}
}

Use a unique event_id for every completed repetition.
The balance metric is a camera-derived proxy.

## AI Endpoints

POST /api/ai/demo-audit
Body: {"fixture":"standard"}

POST /api/ai/voice
Body: {"cue":"Session completed."}

Prepend the backend base URL to returned audio_url.
If audio_url is null, use browser speech fallback.

## Current Limitations

Adaption live inference is pending.
UNAVAILABLE is an expected model response.
Gemini currently uses synthetic demo fixtures.
Frame auditing is not implemented.
This is an experimental movement-feedback prototype.
Clinical injury prediction has not been validated.

## Testing

40 automated tests passed.
Synthetic session workflow verified.

# KineticGuard · Phase 1

A localhost demo for UNSCRIPTED Track 4. Run a five-rep squat set with deterministic measurements, get live coaching cues from FastAPI, and reopen your saved sets. Both preview modes use simulated data. The webcam preview and pose overlay run locally in the browser.

## Run locally

Use Python 3.11 or newer and Node.js 22.12 or newer. Run these commands from the repository root.

Install dependencies once:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

Terminal 1:

```bash
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
npm --prefix frontend run dev
```

- Demo at [http://localhost:5173](http://localhost:5173)
- FastAPI health check at [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- HTTP API reference at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Vite proxies `/api` and `/ws` to FastAPI. SQLite creates `backend/data/kineticguard.sqlite3` on first start. Set `KINETICGUARD_DB` before starting FastAPI to use another database file. The demo runs offline after installation and uses no API keys.

## Judge walkthrough

1. In Setup, choose **Use fixture mode**. To show the live pose overlay, choose **Enable camera** and face the laptop with your head and feet inside the guides. The overlay draws visible joints in red and connects them with faint green lines. Fixture mode is available if camera permission is denied.
2. Select **Start set** in Ready. Wait for **Connected**, then select **Simulate next rep**. Each click sends a WebSocket event. The counter advances when FastAPI acknowledges the saved rep.
3. Compare reps 1 and 3. Rep 3 shows 19° of knee valgus, a 61% / 39% split, and a **High** severity cue. The results are labeled **Simulated data** in both modes.
4. Rep 5 opens Review automatically. For an early-finish demo, start a second set, wait for one or two acknowledgements, then select **End set**.
5. Select **View history** and open either review. The results survive a page reload or backend restart. If the live connection drops during recording, select **Reconnect**. The browser resends any pending rep with its original event ID.

The visual overlay uses Google's MediaPipe Pose Landmarker Lite model. Its output drives the drawing. The **Simulate next rep** button continues to send fixture data for coaching. The bundled model is distributed under Apache 2.0. [Model card and license](https://huggingface.co/litert-community/MediaPipe-PoseLandmarker-Lite)

## Phase 1 API

HTTP creates, finishes, and reads sessions. `GET /sessions` lists finished sets. `GET /sessions/{session_id}` includes the reps and summary. The post-set `POST /sessions/{session_id}/visual-review` stub returns HTTP 501.

The browser sends text JSON to `WS /ws/sessions/{session_id}`. Each `rep` event carries `schema_version: 1`, UUIDs for `session_id` and `event_id`, a one-based `rep_index`, `movement_type: "squat"`, a timezone-aware ISO timestamp, and confidence from 0 to 1. Measurements include knee valgus in degrees, a left/right split in percentages, and landing stiffness. Unavailable measurements are null and have corresponding entries in `unavailable_reasons`. Landing stiffness is always unavailable for squats.

A `rep_ack` includes the event and session IDs, index, simulated severity, and cue. An identical event replay receives the saved acknowledgement. New events for finished sets and events that fail validation receive an `error` response. Reconnect from the recording screen to retry a pending rep. Finish the set before reloading to reopen it from History.

## Checks

```bash
.venv/bin/python -m unittest backend.test_sessions -v
npm --prefix frontend run check
npm --prefix frontend run build
```

To serve the production build on localhost with FastAPI still running:

```bash
npm --prefix frontend run preview
```

Open [http://localhost:4173](http://localhost:4173).

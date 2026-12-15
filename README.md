# KineticGuard · Phase 1

A localhost demo for UNSCRIPTED Track 4. Count five squats using your webcam or run a fixture set to see sample measurements and coaching cues. Both modes save completed reps through FastAPI. The webcam preview and pose tracking run in the browser.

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

1. Choose **Enable camera** for live counting. Face the laptop and keep your hips, knees, and ankles inside the frame. If the camera is unavailable, choose **Use fixture mode**.
2. Select **Start set** and wait for **Connected**. For live counting, stand upright briefly, lower into a squat, then return to standing. In fixture mode, select **Simulate next rep** to see sample form measurements and cues.
3. The count advances when FastAPI acknowledges the saved rep. The fifth rep opens Review. You can also end the set early and reopen the saved results from History.
4. If the connection drops, stop moving and select **Reconnect**. The browser retries any pending rep using its original event ID.

Google's MediaPipe Pose Landmarker Lite model supplies landmarks for the overlay and live counter. The counter uses smoothed 3D knee angles and relative hip height, with separate thresholds for lowering and returning to standing. It discards a partial rep if tracking is lost. Live counts do not provide form scores yet. Fixture results show simulated form measurements and cues. [Model card and license](https://huggingface.co/litert-community/MediaPipe-PoseLandmarker-Lite)

## Phase 1 API

HTTP creates, finishes, and reads sessions. `GET /sessions` lists finished sets. `GET /sessions/{session_id}` includes the reps and summary. The post-set `POST /sessions/{session_id}/visual-review` stub returns HTTP 501.

The browser sends text JSON to `WS /ws/sessions/{session_id}`. Each `rep` event carries `schema_version: 1`, UUIDs for `session_id` and `event_id`, a one-based `rep_index`, `movement_type: "squat"`, a timezone-aware ISO timestamp, and confidence from 0 to 1. Measurements include knee valgus in degrees, a left/right split in percentages, and landing stiffness. Unavailable measurements are null and have corresponding entries in `unavailable_reasons`. Landing stiffness is always unavailable for squats.

A `rep_ack` includes the event and session IDs, index, simulated severity, and cue. An identical event replay receives the saved acknowledgement. New events for finished sets and events that fail validation receive an `error` response. Reconnect from the recording screen to retry a pending rep. Finish the set before reloading to reopen it from History.

## Checks

```bash
.venv/bin/python -m unittest backend.test_sessions -v
npm --prefix frontend test
npm --prefix frontend run check
npm --prefix frontend run build
```

To serve the production build on localhost with FastAPI still running:

```bash
npm --prefix frontend run preview
```

Open [http://localhost:4173](http://localhost:4173).

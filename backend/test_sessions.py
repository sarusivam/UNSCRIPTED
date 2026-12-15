import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from .main import create_app


def sample(session_id, index=1):
    return {
        "type": "rep",
        "schema_version": 1,
        "event_id": str(uuid4()),
        "session_id": session_id,
        "rep_index": index,
        "movement_type": "squat",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "confidence": 0.95,
        "measurements": {
            "knee_valgus_deg": 19,
            "lr_weight_split": {"left": 61, "right": 39},
            "hip_deceleration_stiffness": None,
            "unavailable_reasons": {
                "hip_deceleration_stiffness": "Landing stiffness is unavailable for squats."
            },
        },
    }


class SessionTests(unittest.TestCase):
    def test_retry_finish_restart_and_session_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "demo.sqlite3"
            with TestClient(create_app(database)) as client:
                self.assertEqual(client.get("/health").json(), {"status": "ok"})
                first = client.post("/sessions", json={"mode": "fixture"})
                self.assertEqual(first.status_code, 201)
                session_id = first.json()["id"]
                second_id = client.post("/sessions", json={"mode": "camera"}).json()["id"]
                event = sample(session_id)
                route = f"/ws/sessions/{session_id}"
                with client.websocket_connect(route) as socket:
                    socket.send_json(event)
                    acknowledgement = socket.receive_json()
                    self.assertEqual(acknowledgement["event_id"], event["event_id"])
                    self.assertEqual(acknowledgement["severity"], "HIGH")

                with client.websocket_connect(route) as socket:
                    socket.send_json(event)
                    self.assertEqual(socket.receive_json(), acknowledgement)
                    socket.send_json({**event, "confidence": 0.9})
                    self.assertEqual(socket.receive_json()["code"], "event_conflict")

                with client.websocket_connect(f"/ws/sessions/{second_id}") as socket:
                    socket.send_json(event)
                    self.assertEqual(socket.receive_json()["code"], "session_mismatch")
                    socket.send_json({**event, "session_id": second_id})
                    self.assertEqual(socket.receive_json()["type"], "rep_ack")

                finish = f"/sessions/{session_id}/finish"
                saved = client.post(finish).json()
                self.assertEqual(saved["summary"]["completed_reps"], 1)
                self.assertEqual(saved["reps"][0]["feedback"], acknowledgement)
                self.assertEqual(client.post(finish).json(), saved)
                with client.websocket_connect(route) as socket:
                    socket.send_json(sample(session_id, index=2))
                    self.assertEqual(socket.receive_json()["code"], "session_finished")

            with TestClient(create_app(database)) as restarted:
                self.assertEqual(restarted.get(f"/sessions/{session_id}").json(), saved)
                self.assertEqual(restarted.get("/sessions").json()[0]["id"], session_id)
                separate = restarted.get(f"/sessions/{second_id}").json()
                self.assertEqual(separate["summary"]["completed_reps"], 1)
                self.assertEqual(separate["reps"][0]["event"]["session_id"], second_id)

    def test_invalid_events_leave_the_socket_and_session_usable(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory) / "demo.sqlite3")) as client:
                session_id = client.post("/sessions", json={"mode": "fixture"}).json()["id"]
                with client.websocket_connect(f"/ws/sessions/{session_id}") as socket:
                    socket.send_text("invalid JSON")
                    self.assertEqual(socket.receive_json()["code"], "invalid_json")

                    event = sample(session_id)
                    socket.send_json({**event, "schema_version": True})
                    self.assertEqual(socket.receive_json()["code"], "invalid_event")

                    event["measurements"]["knee_valgus_deg"] = None
                    socket.send_json(event)
                    self.assertEqual(socket.receive_json()["code"], "invalid_event")

                    event["measurements"]["unavailable_reasons"]["knee_valgus_deg"] = "Sample unavailable."
                    socket.send_json(event)
                    self.assertEqual(socket.receive_json()["type"], "rep_ack")

                    socket.send_json(sample(session_id, index=3))
                    self.assertEqual(socket.receive_json()["code"], "unexpected_rep")
                    socket.send_json(sample(session_id, index=2))
                    self.assertEqual(socket.receive_json()["type"], "rep_ack")

                self.assertEqual(client.get(f"/sessions/{session_id}").json()["summary"]["completed_reps"], 2)
                self.assertEqual(client.post(f"/sessions/{session_id}/visual-review").status_code, 501)

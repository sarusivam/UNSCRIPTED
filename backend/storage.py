import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .models import SCHEMA_VERSION, TARGET_REPS, Mode, RepEvent, fixture_feedback

SEVERITIES = ("LOW", "MODERATE", "HIGH")


class SessionError(Exception):
    def __init__(self, code: str, message: str, status: int = 409):
        super().__init__(message)
        self.code = code
        self.status = status


class Store:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT
                );
                CREATE TABLE IF NOT EXISTS reps (
                    session_id TEXT NOT NULL REFERENCES sessions (id),
                    event_id TEXT NOT NULL,
                    rep_index INTEGER NOT NULL,
                    event TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    cue TEXT NOT NULL,
                    PRIMARY KEY (session_id, event_id),
                    UNIQUE (session_id, rep_index)
                );
            """)

    def start(self, mode: Mode):
        session_id = str(uuid4())
        with self.connection() as connection:
            connection.execute(
                "INSERT INTO sessions (id, mode, started_at) VALUES (?, ?, ?)",
                (session_id, mode, now()),
            )
            return self.detail(connection, self.session(connection, session_id))

    def get(self, session_id: str):
        with self.connection() as connection:
            return self.detail(connection, self.session(connection, session_id))

    def list_finished(self):
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM sessions WHERE finished_at IS NOT NULL ORDER BY finished_at DESC"
            ).fetchall()
            return [self.detail(connection, row, include_reps=False) for row in rows]

    def finish(self, session_id: str):
        with self.connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            session = self.session(connection, session_id)
            if session["finished_at"] is None:
                connection.execute(
                    "UPDATE sessions SET finished_at = ? WHERE id = ?", (now(), session_id)
                )
            return self.detail(connection, self.session(connection, session_id))

    def store_rep(self, session_id: str, event: RepEvent):
        if session_id != str(event.session_id):
            raise SessionError("session_mismatch", "The event belongs to a different session.", 422)
        event_id = str(event.event_id)
        payload = event.model_dump(mode="json")
        with self.connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            session = self.session(connection, session_id)
            existing = connection.execute(
                "SELECT * FROM reps WHERE session_id = ? AND event_id = ?",
                (session_id, event_id),
            ).fetchone()
            if existing is not None:
                if json.loads(existing["event"]) != payload:
                    raise SessionError("event_conflict", "This event ID was already used for different data.")
                return self.acknowledgement(existing)

            if session["finished_at"] is not None:
                raise SessionError("session_finished", "This set has already ended.")
            recorded = connection.execute(
                "SELECT COUNT(*) FROM reps WHERE session_id = ?", (session_id,)
            ).fetchone()[0]
            if recorded == TARGET_REPS:
                raise SessionError("set_full", "All five reps are already saved.")
            if event.rep_index != recorded + 1:
                raise SessionError("unexpected_rep", f"Expected rep {recorded + 1}.")

            severity, cue = fixture_feedback(event)
            connection.execute(
                "INSERT INTO reps (session_id, event_id, rep_index, event, severity, cue) VALUES (?, ?, ?, ?, ?, ?)",
                (session_id, event_id, event.rep_index, json.dumps(payload), severity, cue),
            )
            return {
                "type": "rep_ack",
                "schema_version": SCHEMA_VERSION,
                "event_id": event_id,
                "session_id": session_id,
                "rep_index": event.rep_index,
                "simulated": True,
                "severity": severity,
                "cue": cue,
            }

    @staticmethod
    def session(connection, session_id):
        row = connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise SessionError("session_missing", "This session was not found.", 404)
        return row

    @staticmethod
    def acknowledgement(rep):
        return {
            "type": "rep_ack",
            "schema_version": SCHEMA_VERSION,
            "event_id": rep["event_id"],
            "session_id": rep["session_id"],
            "rep_index": rep["rep_index"],
            "simulated": True,
            "severity": rep["severity"],
            "cue": rep["cue"],
        }

    def detail(self, connection, session, include_reps=True):
        reps = connection.execute(
            "SELECT * FROM reps WHERE session_id = ? ORDER BY rep_index", (session["id"],)
        ).fetchall()
        counts = dict.fromkeys(SEVERITIES, 0)
        for rep in reps:
            counts[rep["severity"]] += 1
        result = {
            "schema_version": SCHEMA_VERSION,
            "id": session["id"],
            "mode": session["mode"],
            "movement_type": "squat",
            "started_at": session["started_at"],
            "finished_at": session["finished_at"],
            "simulated": True,
            "summary": {
                "completed_reps": len(reps),
                "target_reps": TARGET_REPS,
                "severity_counts": counts,
                "highest_severity": next((severity for severity in reversed(SEVERITIES) if counts[severity]), None),
            },
        }
        if include_reps:
            result["reps"] = [
                {"event": json.loads(rep["event"]), "feedback": self.acknowledgement(rep)}
                for rep in reps
            ]
        return result


def now():
    return datetime.now(timezone.utc).isoformat()

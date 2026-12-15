import json
from uuid import uuid4
from datetime import datetime, timezone
from app.core.database import get_connection


def create_session(config):
    session_id = str(uuid4())
    started_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO sessions
            (session_id, status, started_at, config, rep_count)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session_id,
            "active",
            started_at,
            json.dumps(config.model_dump()),
            0
        ))

    return get_session(session_id)


def get_session(session_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?",
            (session_id,)
        ).fetchone()

        if row is None:
            return None

        session = dict(row)
        session["config"] = json.loads(session["config"])

        events = conn.execute("""
            SELECT * FROM events
            WHERE session_id = ?
            ORDER BY rep_id
        """, (session_id,)).fetchall()

        session["events"] = {
            event["event_id"]: {
                "telemetry": json.loads(event["telemetry"]),
                "result": json.loads(event["result"])
            }
            for event in events
        }

        return session


def record_event(session_id, telemetry, result):
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO events
            (session_id, event_id, rep_id, telemetry, result)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session_id,
            telemetry.event_id,
            telemetry.rep_id,
            telemetry.model_dump_json(),
            result.model_dump_json()
        ))

        conn.execute("""
            UPDATE sessions
            SET rep_count = MAX(rep_count, ?)
            WHERE session_id = ?
        """, (telemetry.rep_id, session_id))


def end_session(session_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE sessions
            SET status = ?, ended_at = ?
            WHERE session_id = ? AND status = 'active'
        """, (
            "completed",
            datetime.now(timezone.utc).isoformat(),
            session_id
        ))

    return get_session(session_id)


def get_history(limit=50):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT session_id, status, started_at,
                   ended_at, rep_count
            FROM sessions
            WHERE status = 'completed'
            ORDER BY started_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]

import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///./kineticguard.db"
)

DB_PATH = Path(
    database_url.removeprefix("sqlite:///")
).resolve()


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                config TEXT NOT NULL,
                rep_count INTEGER DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                session_id TEXT NOT NULL,
                event_id TEXT NOT NULL,
                rep_id INTEGER NOT NULL,
                telemetry TEXT NOT NULL,
                result TEXT NOT NULL,
                PRIMARY KEY (session_id, event_id)
            )
        """)


init_db()

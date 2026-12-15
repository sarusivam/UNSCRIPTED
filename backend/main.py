import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from .models import SCHEMA_VERSION, RepEvent, SessionStart
from .storage import SessionError, Store

DEFAULT_DB = Path(__file__).resolve().parent / "data" / "kineticguard.sqlite3"
ALLOWED_ORIGINS = {
    f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 4173)
}


def create_app(db_path: Path | None = None):
    store = Store(db_path or Path(os.environ.get("KINETICGUARD_DB", str(DEFAULT_DB))))

    @asynccontextmanager
    async def lifespan(_app):
        await run_in_threadpool(store.initialize)
        yield

    app = FastAPI(title="KineticGuard Phase 1", lifespan=lifespan)

    @app.exception_handler(SessionError)
    async def handle_session_error(_request: Request, error: SessionError):
        return JSONResponse(status_code=error.status, content={"detail": str(error)})

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/sessions", status_code=201)
    def start_session(payload: SessionStart):
        return store.start(payload.mode)

    @app.get("/sessions")
    def list_sessions():
        return store.list_finished()

    @app.get("/sessions/{session_id}")
    def get_session(session_id: UUID):
        return store.get(str(session_id))

    @app.post("/sessions/{session_id}/finish")
    def finish_session(session_id: UUID):
        return store.finish(str(session_id))

    @app.post("/sessions/{session_id}/visual-review", status_code=501)
    def visual_review(session_id: UUID):
        return {"detail": "Visual review is not implemented in Phase 1."}

    @app.websocket("/ws/sessions/{session_id}")
    async def live_reps(socket: WebSocket, session_id: UUID):
        origin = socket.headers.get("origin")
        if origin is not None and origin not in ALLOWED_ORIGINS:
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            try:
                await run_in_threadpool(store.get, str(session_id))
            except SessionError as error:
                await socket.send_json(error_message(error.code, str(error)))
                await socket.close(code=1008)
                return

            while True:
                message = await socket.receive()
                if message["type"] == "websocket.disconnect":
                    return
                if message.get("text") is None:
                    await socket.send_json(error_message("invalid_event", "Send a structured JSON rep event."))
                    continue
                try:
                    raw = json.loads(message["text"])
                except ValueError:
                    await socket.send_json(error_message("invalid_json", "Send a valid JSON rep event."))
                    continue

                event_id = raw.get("event_id") if isinstance(raw, dict) else None
                event_id = event_id[:36] if isinstance(event_id, str) else None
                try:
                    event = RepEvent.model_validate(raw)
                    response = await run_in_threadpool(store.store_rep, str(session_id), event)
                except ValidationError as error:
                    issue = error.errors(include_input=False)[0]
                    field = ".".join(map(str, issue["loc"])) or "payload"
                    response = error_message("invalid_event", f"{field}: {issue['msg']}", event_id)
                except SessionError as error:
                    response = error_message(error.code, str(error), event_id)
                await socket.send_json(response)
        except WebSocketDisconnect:
            return

    return app


def error_message(code: str, message: str, event_id: str | None = None):
    return {
        "type": "error",
        "schema_version": SCHEMA_VERSION,
        "code": code,
        "message": message,
        "event_id": event_id,
    }


app = create_app()

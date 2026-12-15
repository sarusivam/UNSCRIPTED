from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool
from pydantic import ValidationError

from app.models.schemas import Telemetry
from app.routes.session import analyze

router = APIRouter()


@router.websocket("/ws/live")
async def live_feedback(websocket: WebSocket):
    await websocket.accept()

    try:
        while True:
            try:
                data = await websocket.receive_json()
                telemetry = Telemetry.model_validate(data)

                result = await run_in_threadpool(
                    analyze, telemetry
                )

                if hasattr(result, "model_dump"):
                    result = result.model_dump(mode="json")

                await websocket.send_json(result)

            except (ValidationError, ValueError):
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid telemetry payload"
                })

            except HTTPException as exc:
                await websocket.send_json({
                    "type": "error",
                    "message": exc.detail
                })

    except WebSocketDisconnect:
        pass

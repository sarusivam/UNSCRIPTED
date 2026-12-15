from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="KineticGuard API",
    version="0.1.0",
    description="Camera-based movement feedback prototype"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def root():
    return {
        "project": "KineticGuard",
        "team": "EternalHighGang",
        "version": "0.1.0",
        "status": "running"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "kineticguard-backend"
    }

from app.routes.session import router as session_router
from app.routes.websocket import router as websocket_router

app.include_router(session_router)
app.include_router(websocket_router)

from app.routes.analytics import router as analytics_router

app.include_router(analytics_router)

from fastapi.staticfiles import StaticFiles
from app.services.audio_cache import CACHE_DIR

app.mount(
    "/audio",
    StaticFiles(directory=str(CACHE_DIR)),
    name="audio"
)

from app.routes.ai import router as ai_router

app.include_router(ai_router)

from app.routes.system import router as system_router
app.include_router(system_router)

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import ENVIRONMENT, FRONTEND_DIR, UPLOAD_DIR
from backend.app.database import init_database
from backend.app.routers.admin import router as admin_router
from backend.app.routers.ai_assistant import router as ai_router
from backend.app.routers.appointments import router as appointments_router
from backend.app.routers.auth import router as auth_router
from backend.app.routers.dashboard import router as dashboard_router
from backend.app.routers.emergency import router as emergency_router
from backend.app.routers.family import router as family_router
from backend.app.routers.medications import router as medications_router
from backend.app.routers.notifications import router as notifications_router
from backend.app.routers.records import router as records_router
from backend.app.services.websocket_hub import ws_hub


@asynccontextmanager
async def lifespan(_: FastAPI):
    if ENVIRONMENT == "production" and os.getenv("CARENEXA_DEMO") == "1":
        raise RuntimeError("Demo sign-in must be disabled in production.")
    init_database()
    yield


app = FastAPI(
    title="CareNexa Healthcare API",
    description="Smart, interconnected healthcare management for seniors and care teams.",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CARENEXA_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=bool(allowed_origins),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.websocket("/ws/events")
async def websocket_endpoint(websocket: WebSocket):
    await ws_hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_hub.disconnect(websocket)
    except Exception:
        ws_hub.disconnect(websocket)


app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(medications_router)
app.include_router(family_router)
app.include_router(records_router)
app.include_router(appointments_router)
app.include_router(emergency_router)
app.include_router(notifications_router)
app.include_router(ai_router)
app.include_router(admin_router)


@app.get("/api/v1/health", tags=["Health Telemetry"])
def health_check():
    return {
        "status": "healthy",
        "service": "CareNexa Core API",
        "version": "2.0.0",
        "guardrails": "Active",
    }


if UPLOAD_DIR.exists():
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        index_file = FRONTEND_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return {"message": "CareNexa frontend unavailable"}

"""FastAPI entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .db import init_db
from .routers import agents, tasks, dashboard, keys
from .models.auth import ApiKey
from .auth import MASTER_KEY

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("swarm")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Bootstrap: ensure master admin key exists in DB (for /api/keys management)
    from .db import SessionLocal
    from .models.auth import ApiKey as _AK
    db = SessionLocal()
    try:
        existing = db.query(_AK).filter(_AK.key == MASTER_KEY).first()
        if not existing:
            bootstrap = _AK(key=MASTER_KEY, name="bootstrap-admin", role="admin", enabled=True)
            db.add(bootstrap)
            db.commit()
            log.info(f"🔑 Bootstrapped admin key (from env SWARM_MASTER_KEY)")
    finally:
        db.close()
    log.info("🐂 Darkatek Swarm initialized")
    yield


app = FastAPI(
    title="Darkatek Swarm",
    version="0.2.0",
    description="Agent swarm orchestrator for the Bot Army. v0.2 adds API key auth + Discord webhooks.",
    lifespan=lifespan,
)

app.include_router(agents.router)
app.include_router(tasks.router)
app.include_router(keys.router)
app.include_router(dashboard.router)

# Serve frontend static (Tailwind, JS, etc.)
STATIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "darkatek-swarm",
        "version": "0.2.0",
        "features": ["agents", "tasks", "auth", "webhooks"],
    }
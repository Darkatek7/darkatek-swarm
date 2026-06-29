"""FastAPI entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .db import init_db
from .routers import agents, tasks, dashboard

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("swarm")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    log.info("🐂 Darkatek Swarm initialized")
    yield


app = FastAPI(
    title="Darkatek Swarm",
    version="0.1.0",
    description="Agent swarm orchestrator for the Bot Army.",
    lifespan=lifespan,
)

app.include_router(agents.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)

# Serve frontend static (Tailwind, JS, etc.)
STATIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "darkatek-swarm"}
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from backend.app.api.router import main_router
from backend.app.core.middleware.cors import setup_cors
from backend.app.core.middleware.security import SecurityHeadersMiddleware
from backend.app.db.database import engine, new_session

logger = logging.getLogger(__name__)

async def startup_tasks(app: FastAPI) -> None:
    logger.info("Starting Forma backend")
    app.state.sessions = new_session

async def shutdown_tasks() -> None:
    logger.info("Stopping Forma backend")
    await engine.dispose()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await startup_tasks(app)
    try:
        yield
    finally:
        await shutdown_tasks()

app = FastAPI(
    title="Forma API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
    lifespan=lifespan,
)

app.include_router(main_router)

setup_cors(app)
app.add_middleware(SecurityHeadersMiddleware)

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.routes import router
from backend.app.db.session import create_engine, session_factory


@asynccontextmanager
async def lifespan(app):
    app.state.password = os.environ.get("APP_PASSWORD", "")
    app.state.secret = os.environ.get("APP_SECRET", "")
    if not app.state.password or len(app.state.secret) < 24:
        raise RuntimeError("Configure APP_PASSWORD and APP_SECRET (>=24 characters) in .env")
    app.state.public_url = os.environ.get("PUBLIC_URL", "http://localhost:8000").rstrip("/")
    app.state.login_failures = {}
    engine = create_engine()
    app.state.sessions = session_factory(engine)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Forma Workout", docs_url=None, redoc_url=None, lifespan=lifespan)
app.include_router(router)


@app.middleware("http")
async def protect_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        allowed = {request.app.state.public_url, str(request.base_url).rstrip("/")}
        if origin and origin.rstrip("/") not in allowed:
            return JSONResponse({"detail": "Недопустимый Origin"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

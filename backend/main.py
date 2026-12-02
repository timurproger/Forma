import os
import re
from contextlib import asynccontextmanager
from ipaddress import ip_address
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse

from backend.app.api.router import main_router
from backend.app.core.config import settings
from backend.app.db.database import engine, new_session


async def startup_tasks(app: FastAPI):
    app.state.public_url = os.environ.get("PUBLIC_URL", "http://localhost:8000").rstrip(
        "/"
    )
    app.state.sessions = new_session


async def shutdown_tasks():
    await engine.dispose()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await startup_tasks(app)
        yield
    finally:
        await shutdown_tasks()


app = FastAPI(title="Forma Workout", docs_url=None, redoc_url=None, lifespan=lifespan)


@app.get("/docs", include_in_schema=False)
async def local_docs(request: Request):
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    if (
        not settings.DEBUG
        or urlsplit(request.app.state.public_url).hostname not in local_hosts
        or request.url.hostname not in local_hosts
        or request.client is None
        or not is_loopback(request.client.host)
    ):
        raise HTTPException(404, "Not Found")
    return get_swagger_ui_html(
        openapi_url=request.app.openapi_url,
        title=f"{request.app.title} - Swagger UI",
    )


def is_loopback(host: str) -> bool:
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


@app.get("/health")
async def health():
    return {"status": "ok"}


cors_origins = [origin for origin in settings.CORS_ORIGINS if origin != "*"]
local_origin_pattern = (
    r"https?://(?:localhost|127\.0\.0\.1)(?::[0-9]{1,5})?" if settings.DEBUG else None
)

app.include_router(main_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=local_origin_pattern,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def protect_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        allowed = {
            request.app.state.public_url,
            str(request.base_url).rstrip("/"),
            *cors_origins,
        }
        if origin:
            is_local = local_origin_pattern and re.fullmatch(
                local_origin_pattern, origin
            )
            if origin not in allowed and not is_local:
                return JSONResponse({"detail": "Недопустимый Origin"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

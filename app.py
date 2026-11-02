"""Forma: personal workout planner, tracker and iCalendar subscription."""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", str(BASE / "data" / "forma.sqlite3")))
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")
APP_SECRET = os.environ.get("APP_SECRET", "")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://localhost:8000").rstrip("/")
COOKIE_SECURE = PUBLIC_URL.startswith("https://")
if not APP_PASSWORD or not APP_SECRET or len(APP_SECRET) < 24:
    raise RuntimeError("Configure APP_PASSWORD and APP_SECRET (>=24 characters) in .env")


@contextmanager
def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 10000")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def initialize():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.execute("PRAGMA journal_mode = WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS programs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
          location TEXT NOT NULL DEFAULT 'gym', color TEXT NOT NULL DEFAULT '#A4F66E',
          exercises TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          program_id INTEGER REFERENCES programs(id) ON DELETE SET NULL,
          title TEXT NOT NULL, start_utc TEXT NOT NULL,
          duration_minutes INTEGER NOT NULL DEFAULT 60,
          status TEXT NOT NULL DEFAULT 'planned',
          notes TEXT NOT NULL DEFAULT '',
          snapshot TEXT NOT NULL, logs TEXT NOT NULL,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_sessions_start ON sessions(start_utc);
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES ('calendar_token', ?)", (secrets.token_urlsafe(36),))


@asynccontextmanager
async def lifespan(_app):
    initialize()
    yield


app = FastAPI(title="Forma Workout", docs_url=None, redoc_url=None, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_utc(raw: str):
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError("missing timezone")
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise HTTPException(422, "Дата должна содержать временную зону")


def sign(expiry: int):
    return hmac.new(APP_SECRET.encode(), str(expiry).encode(), hashlib.sha256).hexdigest()


def token_valid(value: str):
    try:
        exp_str, mac = value.split(".", 1)
        exp = int(exp_str)
        return exp > int(time.time()) and hmac.compare_digest(mac, sign(exp))
    except (ValueError, AttributeError):
        return False


def require_user(request: Request):
    if not token_valid(request.cookies.get("forma_session", "")):
        raise HTTPException(401, "Необходимо войти в приложение")
    return True


# All state-changing routes must have a same-origin Origin header when it is supplied.
@app.middleware("http")
async def protect_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin:
            # Host header is accepted from the reverse proxy, but exact public URL wins in prod.
            allowed = {PUBLIC_URL, str(request.base_url).rstrip("/")}
            if origin.rstrip("/") not in allowed:
                return JSONResponse({"detail": "Недопустимый Origin"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


class LoginPayload(BaseModel):
    password: str


# Local in-memory rate-limit for single-user app. Use reverse-proxy limit as well for public exposure.
_login_failures: dict[str, list[float]] = {}


@app.post("/api/login")
def login(payload: LoginPayload, request: Request):
    addr = request.client.host if request.client else "unknown"
    now = time.monotonic()
    failures = [t for t in _login_failures.get(addr, []) if now - t < 900]
    if len(failures) >= 8:
        raise HTTPException(429, "Слишком много попыток. Попробуйте через 15 минут")
    if not hmac.compare_digest(payload.password.encode(), APP_PASSWORD.encode()):
        failures.append(now)
        _login_failures[addr] = failures
        raise HTTPException(401, "Неверный пароль")
    _login_failures.pop(addr, None)
    exp = int(time.time()) + 14 * 86400
    resp = JSONResponse({"ok": True})
    resp.set_cookie("forma_session", f"{exp}.{sign(exp)}", max_age=14 * 86400,
                    httponly=True, secure=COOKIE_SECURE, samesite="strict", path="/")
    return resp


@app.post("/api/logout")
def logout(response: Response):
    response.delete_cookie("forma_session", path="/")
    return {"ok": True}


@app.get("/api/me")
def me(request: Request):
    return {"authenticated": token_valid(request.cookies.get("forma_session", ""))}


class SetSpec(BaseModel):
    reps: int = Field(default=10, ge=1, le=200)
    weight: float = Field(default=0, ge=0, le=2000)
    rest: int = Field(default=90, ge=0, le=3600)


class ExerciseSpec(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: list[SetSpec] = Field(min_length=1, max_length=20)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Укажите название упражнения")
        return value


class ProgramPayload(BaseModel):
    name: str = Field(min_length=1, max_length=90)
    description: str = Field(default="", max_length=1000)
    location: str = Field(default="gym", pattern="^(gym|home|any)$")
    color: str = Field(default="#A4F66E", pattern=r"^#[0-9a-fA-F]{6}$")
    exercises: list[ExerciseSpec] = Field(min_length=1, max_length=30)

    @field_validator("name")
    @classmethod
    def trim_title(cls, v):
        return v.strip() or (_ for _ in ()).throw(ValueError("Название обязательно"))


def program_dict(row):
    item = dict(row)
    item["exercises"] = json.loads(item["exercises"])
    return item


@app.get("/api/programs", dependencies=[Depends(require_user)])
def list_programs():
    with db() as c:
        return [program_dict(r) for r in c.execute("SELECT * FROM programs ORDER BY id DESC")]


@app.post("/api/programs", status_code=201, dependencies=[Depends(require_user)])
def create_program(data: ProgramPayload):
    with db() as c:
        cur = c.execute("INSERT INTO programs (name,description,location,color,exercises,created_at) VALUES (?,?,?,?,?,?)",
                        (data.name, data.description, data.location, data.color,
                         json.dumps([e.model_dump() for e in data.exercises], ensure_ascii=False), utc_now()))
        return {"id": cur.lastrowid}


@app.put("/api/programs/{program_id}", dependencies=[Depends(require_user)])
def update_program(program_id: int, data: ProgramPayload):
    with db() as c:
        cur = c.execute("UPDATE programs SET name=?,description=?,location=?,color=?,exercises=? WHERE id=?",
                        (data.name, data.description, data.location, data.color,
                         json.dumps([e.model_dump() for e in data.exercises], ensure_ascii=False), program_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Программа не найдена")
    return {"ok": True}


@app.delete("/api/programs/{program_id}", dependencies=[Depends(require_user)])
def delete_program(program_id: int):
    with db() as c:
        cur = c.execute("DELETE FROM programs WHERE id=?", (program_id,))
        if not cur.rowcount:
            raise HTTPException(404, "Программа не найдена")
    return {"ok": True}


class SchedulePayload(BaseModel):
    program_id: int
    start_utc: datetime
    duration_minutes: int = Field(default=60, ge=15, le=360)
    notes: str = Field(default="", max_length=1500)
    repeat_weeks: int = Field(default=1, ge=1, le=52)
    timezone_name: str = Field(default="UTC", min_length=1, max_length=100)
    status: str = Field(default="planned", pattern="^(planned|completed)$")


def get_program(c, pk):
    row = c.execute("SELECT * FROM programs WHERE id=?", (pk,)).fetchone()
    if row is None:
        raise HTTPException(404, "Программа не найдена")
    return program_dict(row)


def session_dict(row):
    item = dict(row)
    item["snapshot"] = json.loads(item["snapshot"])
    item["logs"] = json.loads(item["logs"])
    return item


@app.get("/api/sessions", dependencies=[Depends(require_user)])
def list_sessions():
    with db() as c:
        return [session_dict(r) for r in c.execute("SELECT * FROM sessions ORDER BY start_utc ASC")]


@app.post("/api/sessions", status_code=201, dependencies=[Depends(require_user)])
def schedule(data: SchedulePayload):
    if data.start_utc.tzinfo is None:
        raise HTTPException(422, "Дата без временной зоны")
    try:
        local_zone = ZoneInfo(data.timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, "Неизвестный часовой пояс")
    if data.status == "completed" and data.repeat_weeks != 1:
        raise HTTPException(422, "Завершённую тренировку нельзя повторять автоматически")
    start_local = data.start_utc.astimezone(local_zone)
    with db() as c:
        prog = get_program(c, data.program_id)
        snapshot = {"name": prog["name"], "location": prog["location"], "color": prog["color"], "exercises": prog["exercises"]}
        logs = [{"name": e["name"], "sets": [{"reps": s["reps"], "weight": s["weight"]} for s in e["sets"]]}
                for e in prog["exercises"]]
        now = utc_now()
        ids = []
        for week in range(data.repeat_weeks):
            start = (start_local + timedelta(weeks=week)).astimezone(timezone.utc)
            cur = c.execute("""INSERT INTO sessions
                (program_id,title,start_utc,duration_minutes,status,notes,snapshot,logs,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (data.program_id, prog["name"], start.isoformat(timespec="seconds").replace("+00:00", "Z"),
                 data.duration_minutes, data.status, data.notes, json.dumps(snapshot, ensure_ascii=False),
                 json.dumps(logs, ensure_ascii=False), now, now))
            ids.append(cur.lastrowid)
    return {"id": ids[0], "ids": ids, "count": len(ids)}


class LoggedSet(BaseModel):
    reps: int = Field(ge=0, le=200)
    weight: float = Field(ge=0, le=2000)


class LoggedExercise(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: list[LoggedSet] = Field(max_length=20)


class SessionUpdate(BaseModel):
    status: str = Field(pattern="^(planned|completed)$")
    notes: str = Field(default="", max_length=1500)
    logs: list[LoggedExercise] = Field(max_length=30)
    start_utc: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=360)


@app.put("/api/sessions/{session_id}", dependencies=[Depends(require_user)])
def update_session(session_id: int, data: SessionUpdate):
    with db() as c:
        old = c.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if old is None:
            raise HTTPException(404, "Тренировка не найдена")
        expected = json.loads(old["snapshot"])["exercises"]
        # No injection of extra, unexpected workouts into historical data.
        if len(expected) != len(data.logs) or any(
            a["name"] != b.name or len(a["sets"]) != len(b.sets)
            for a, b in zip(expected, data.logs)
        ):
            raise HTTPException(422, "Набор упражнений не совпадает с программой")
        if data.start_utc is not None and data.start_utc.tzinfo is None:
            raise HTTPException(422, "Дата без временной зоны")
        start_utc = (data.start_utc.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                     if data.start_utc is not None else old["start_utc"])
        duration = data.duration_minutes if data.duration_minutes is not None else old["duration_minutes"]
        c.execute("UPDATE sessions SET status=?,notes=?,logs=?,start_utc=?,duration_minutes=?,updated_at=? WHERE id=?",
                  (data.status, data.notes, json.dumps([v.model_dump() for v in data.logs], ensure_ascii=False),
                   start_utc, duration, utc_now(), session_id))
    return {"ok": True}


@app.delete("/api/sessions/{session_id}", dependencies=[Depends(require_user)])
def delete_session(session_id: int):
    with db() as c:
        cur = c.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        if not cur.rowcount:
            raise HTTPException(404, "Тренировка не найдена")
    return {"ok": True}


@app.get("/api/settings", dependencies=[Depends(require_user)])
def get_settings():
    with db() as c:
        token = c.execute("SELECT value FROM settings WHERE key='calendar_token'").fetchone()["value"]
    url = f"{PUBLIC_URL}/api/calendar/{token}.ics"
    return {"ics_url": url, "webcal_url": url.replace("https://", "webcal://").replace("http://", "webcal://", 1),
            "public_url": PUBLIC_URL, "https": COOKIE_SECURE}


@app.post("/api/calendar/rotate", dependencies=[Depends(require_user)])
def rotate_calendar_token():
    with db() as c:
        c.execute("UPDATE settings SET value=? WHERE key='calendar_token'", (secrets.token_urlsafe(36),))
    return get_settings()


def ics_text_escape(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def fold_line(line):
    """Fold a content line by UTF-8 octets, including the single-space continuation."""
    out = []
    current = ""
    used = 0
    for ch in line:
        width = len(ch.encode("utf-8"))
        if used + width > 75:
            out.append(current)
            current = " "
            used = 1
        current += ch
        used += width
    out.append(current)
    return "\r\n".join(out)


def format_ics(rows):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Forma Workout//RU", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Forma — тренировки", "X-WR-CALDESC:Мой план тренировок", "REFRESH-INTERVAL;VALUE=DURATION:PT1H"]
    from datetime import timedelta
    for r in rows:
        start = parse_utc(r["start_utc"])
        end = start + timedelta(minutes=r["duration_minutes"])
        snapshot = json.loads(r["snapshot"])
        exercises = ", ".join(ex["name"] for ex in snapshot["exercises"])
        descr = f"Упражнения: {exercises}"
        if r["notes"]:
            descr += "\nЗаметки: " + r["notes"]
        link = f"{PUBLIC_URL}/?session={r['id']}"
        rev = parse_utc(r["updated_at"]).strftime("%Y%m%dT%H%M%SZ")
        lines.extend([
            "BEGIN:VEVENT", f"UID:forma-workout-{r['id']}@forma.local", f"DTSTAMP:{rev}",
            f"LAST-MODIFIED:{rev}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{ics_text_escape('✓ ' if r['status'] == 'completed' else '💪 ')}{ics_text_escape(r['title'])}",
            f"DESCRIPTION:{ics_text_escape(descr)}", f"URL:{link}", "END:VEVENT"
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_line(line) for line in lines) + "\r\n"


@app.get("/api/calendar/{calendar_token}.ics")
def calendar_feed(calendar_token: str):
    with db() as c:
        token = c.execute("SELECT value FROM settings WHERE key='calendar_token'").fetchone()["value"]
        if not hmac.compare_digest(calendar_token, token):
            raise HTTPException(404, "Календарь не найден")
        rows = c.execute("SELECT * FROM sessions ORDER BY start_utc ASC").fetchall()
    return PlainTextResponse(format_ics(rows), media_type="text/calendar; charset=utf-8",
                             headers={"Cache-Control": "private, no-cache, max-age=0", "Content-Disposition": 'inline; filename="forma.ics"'})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(BASE / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(BASE / "static" / "sw.js", media_type="application/javascript")


@app.get("/{path:path}")
def spa(path: str):
    # Don't silently serve the HTML shell for unknown /api paths.
    if path.startswith("api/"):
        raise HTTPException(404, "Маршрут не найден")
    return FileResponse(BASE / "static" / "index.html")

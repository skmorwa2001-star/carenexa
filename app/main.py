"""CareNexa API and web server.

Run from the project folder:
    uvicorn app.main:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import db, security

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
LOCK_AFTER_FAILURES = 5
LOCK_MINUTES = 15


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@asynccontextmanager
async def lifespan(_: FastAPI):
    security._secret()  # raises if CARENEXA_SECRET is missing or too short
    if os.environ.get("CARENEXA_ENV") == "production" and os.environ.get("CARENEXA_DEMO") == "1":
        raise RuntimeError("Demo sign-in must be disabled in production. Remove CARENEXA_DEMO.")
    db.init_db()
    if os.environ.get("CARENEXA_AUTOSEED") == "1":
        from . import seed
        try:
            seed.seed()  # no-op if accounts already exist
        except sqlite3.IntegrityError:
            pass  # another worker finished seeding at the same moment
    yield


app = FastAPI(
    title="CareNexa",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


def get_conn():
    conn = db.connect()
    try:
        yield conn
    finally:
        conn.close()


DBConn = Annotated[sqlite3.Connection, Depends(get_conn)]


def current_user(
    conn: DBConn,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security.bearer)],
) -> dict[str, Any]:
    if creds is None:
        raise HTTPException(status_code=401, detail="Please sign in.", headers={"WWW-Authenticate": "Bearer"})
    user_id, role = security.decode_token(creds.credentials)
    row = conn.execute("SELECT id, username, full_name, role FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or row["role"] != role:
        raise HTTPException(status_code=401, detail="Your session has ended. Please sign in again.")
    return dict(row)


CurrentUser = Annotated[dict[str, Any], Depends(current_user)]


def rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def audit(conn: sqlite3.Connection, user_id: int | None, action: str, detail: str | None = None) -> None:
    conn.execute(
        "INSERT INTO audit (user_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
        (user_id, action, detail, now_iso()),
    )


def log_activity(conn: sqlite3.Connection, patient_id: int, actor: str, text: str) -> None:
    conn.execute(
        "INSERT INTO activity (patient_id, actor, text, created_at) VALUES (?, ?, ?, ?)",
        (patient_id, actor, text, now_iso()),
    )


def require_patient(conn: sqlite3.Connection, user: dict[str, Any], patient_id: int) -> None:
    """Return 404 (not 403) for patients the user is not assigned to, so IDs cannot be probed."""
    found = conn.execute(
        "SELECT 1 FROM user_patients WHERE user_id = ? AND patient_id = ?",
        (user["id"], patient_id),
    ).fetchone()
    if found is None:
        raise HTTPException(status_code=404, detail="Patient not found.")


class LoginIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class TextIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=2000)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(body: LoginIn, conn: DBConn):
    now = datetime.now(timezone.utc)
    row = conn.execute("SELECT * FROM users WHERE username = ?", (body.username,)).fetchone()

    if row is not None and row["locked_until"] and datetime.fromisoformat(row["locked_until"]) > now:
        audit(conn, row["id"], "login_locked")
        conn.commit()
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please wait 15 minutes and try again.")

    if row is None:
        security.verify_password(body.password, security.DUMMY_HASH)
        audit(conn, None, "login_failed", "unknown user")
        conn.commit()
        raise HTTPException(status_code=401, detail="Incorrect username or password.")

    if not security.verify_password(body.password, row["password_hash"]):
        fails = row["failed_logins"] + 1
        locked_until = (now + timedelta(minutes=LOCK_MINUTES)).isoformat() if fails >= LOCK_AFTER_FAILURES else None
        conn.execute(
            "UPDATE users SET failed_logins = ?, locked_until = ? WHERE id = ?",
            (0 if locked_until else fails, locked_until, row["id"]),
        )
        audit(conn, row["id"], "login_failed")
        conn.commit()
        raise HTTPException(status_code=401, detail="Incorrect username or password.")

    conn.execute("UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = ?", (row["id"],))
    audit(conn, row["id"], "login_ok")
    conn.commit()
    return {
        "access_token": security.make_token(row["id"], row["role"]),
        "token_type": "bearer",
        "role": row["role"],
        "full_name": row["full_name"],
        "expires_in": security.TOKEN_MINUTES * 60,
    }


@app.get("/api/auth/me")
def me(user: CurrentUser):
    return user


@app.get("/api/patients")
def list_patients(user: CurrentUser, conn: DBConn):
    return rows(
        conn,
        """SELECT p.id, p.name, p.age, p.room, p.status
           FROM patients p JOIN user_patients up ON up.patient_id = p.id
           WHERE up.user_id = ? ORDER BY p.id""",
        (user["id"],),
    )


@app.get("/api/patients/{pid}")
def patient_detail(pid: int, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (pid,)).fetchone()
    data: dict[str, Any] = {
        "patient": dict(patient),
        "meds": rows(conn, "SELECT id, name, time_label, taken FROM meds WHERE patient_id = ? ORDER BY id", (pid,)),
        "tasks": rows(conn, "SELECT id, text, done FROM tasks WHERE patient_id = ? ORDER BY id", (pid,)),
        "activity": rows(
            conn,
            "SELECT actor, text, created_at FROM activity WHERE patient_id = ? ORDER BY id DESC LIMIT 50",
            (pid,),
        ),
    }
    data["alerts"] = rows(
        conn,
        """SELECT a.id, a.message, a.created_at, a.acknowledged_at,
                  r.full_name AS raised_by, k.full_name AS acknowledged_by
           FROM alerts a
           LEFT JOIN users r ON r.id = a.raised_by
           LEFT JOIN users k ON k.id = a.acknowledged_by
           WHERE a.patient_id = ?
           ORDER BY (a.acknowledged_at IS NOT NULL), a.id DESC LIMIT 20""",
        (pid,),
    )
    # Clinical notes are only shown to clinical staff, not to family or the senior.
    if user["role"] in ("doctor", "caretaker"):
        data["notes"] = rows(
            conn,
            "SELECT author, text, created_at FROM notes WHERE patient_id = ? ORDER BY id DESC",
            (pid,),
        )
    return data


@app.post("/api/patients/{pid}/meds/{mid}/toggle")
def toggle_med(pid: int, mid: int, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "toggle_med")
    cur = conn.execute("UPDATE meds SET taken = 1 - taken WHERE id = ? AND patient_id = ?", (mid, pid))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Medicine not found.")
    med = conn.execute("SELECT name, taken FROM meds WHERE id = ?", (mid,)).fetchone()
    log_activity(conn, pid, user["full_name"], f"{med['name']} marked {'taken' if med['taken'] else 'not taken'}.")
    audit(conn, user["id"], "med_toggle", f"med={mid} patient={pid}")
    conn.commit()
    return {"id": mid, "taken": bool(med["taken"])}


@app.post("/api/patients/{pid}/tasks/{tid}/toggle")
def toggle_task(pid: int, tid: int, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "toggle_task")
    cur = conn.execute("UPDATE tasks SET done = 1 - done WHERE id = ? AND patient_id = ?", (tid, pid))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found.")
    task = conn.execute("SELECT text, done FROM tasks WHERE id = ?", (tid,)).fetchone()
    log_activity(conn, pid, user["full_name"], f"Task “{task['text']}” {'completed' if task['done'] else 'reopened'}.")
    audit(conn, user["id"], "task_toggle", f"task={tid} patient={pid}")
    conn.commit()
    return {"id": tid, "done": bool(task["done"])}


@app.post("/api/patients/{pid}/tasks", status_code=201)
def add_task(pid: int, body: TextIn, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "add_task")
    cur = conn.execute("INSERT INTO tasks (patient_id, text, done) VALUES (?, ?, 0)", (pid, body.text))
    log_activity(conn, pid, user["full_name"], f"New task added: {body.text}")
    audit(conn, user["id"], "task_add", f"patient={pid}")
    conn.commit()
    return {"id": cur.lastrowid, "text": body.text, "done": False}


@app.post("/api/patients/{pid}/notes", status_code=201)
def add_note(pid: int, body: TextIn, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "add_note")
    conn.execute(
        "INSERT INTO notes (patient_id, author, text, created_at) VALUES (?, ?, ?, ?)",
        (pid, user["full_name"], body.text, now_iso()),
    )
    log_activity(conn, pid, user["full_name"], "Added a clinical note.")
    audit(conn, user["id"], "note_add", f"patient={pid}")
    conn.commit()
    return {"ok": True}


@app.post("/api/patients/{pid}/messages", status_code=201)
def send_message(pid: int, body: TextIn, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "send_message")
    log_activity(conn, pid, user["full_name"], f"Message to care team: {body.text}")
    audit(conn, user["id"], "message_send", f"patient={pid}")
    conn.commit()
    return {"ok": True}


@app.post("/api/patients/{pid}/sos", status_code=201)
def raise_sos(pid: int, user: CurrentUser, conn: DBConn):
    require_patient(conn, user, pid)
    security.require(user["role"], "raise_sos")
    patient = conn.execute("SELECT name FROM patients WHERE id = ?", (pid,)).fetchone()
    cur = conn.execute(
        "INSERT INTO alerts (patient_id, raised_by, message, created_at) VALUES (?, ?, ?, ?)",
        (pid, user["id"], f"SOS: {patient['name']} needs help now.", now_iso()),
    )
    log_activity(conn, pid, user["full_name"], "SOS alert raised. Care team notified.")
    audit(conn, user["id"], "sos_raise", f"patient={pid}")
    conn.commit()
    return {"id": cur.lastrowid, "status": "open"}


@app.post("/api/alerts/{aid}/acknowledge")
def acknowledge_alert(aid: int, user: CurrentUser, conn: DBConn):
    alert = conn.execute("SELECT patient_id, acknowledged_at FROM alerts WHERE id = ?", (aid,)).fetchone()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    require_patient(conn, user, alert["patient_id"])
    security.require(user["role"], "ack_sos")
    if alert["acknowledged_at"] is None:
        conn.execute(
            "UPDATE alerts SET acknowledged_by = ?, acknowledged_at = ? WHERE id = ?",
            (user["id"], now_iso(), aid),
        )
        log_activity(conn, alert["patient_id"], user["full_name"], "Acknowledged an SOS alert.")
        audit(conn, user["id"], "sos_ack", f"alert={aid}")
        conn.commit()
    return {"id": aid, "acknowledged": True}


DEMO_USERNAMES = ("margaret", "sarah", "priya", "dr_patel")


def demo_enabled() -> bool:
    """Demo sign-in is off unless the server is started with CARENEXA_DEMO=1. Never enable in production."""
    return os.environ.get("CARENEXA_DEMO") == "1"


def emergency_number() -> str:
    """Number the senior can call directly. Set CARENEXA_EMERGENCY_NUMBER for your region (default 112)."""
    raw = os.environ.get("CARENEXA_EMERGENCY_NUMBER", "112")
    cleaned = "".join(ch for ch in raw if ch.isdigit() or ch == "+")
    return cleaned or "112"


@app.get("/api/config")
def config():
    return {"demo": demo_enabled(), "emergency_number": emergency_number()}


@app.post("/api/demo/login/{username}")
def demo_login(username: str, conn: DBConn):
    """Sign in as a seeded demo account. The session is a real token whose role comes from the database."""
    if not demo_enabled() or username not in DEMO_USERNAMES:
        raise HTTPException(status_code=404, detail="Not found.")
    row = conn.execute("SELECT id, role, full_name FROM users WHERE username = ?", (username,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Not found.")
    audit(conn, row["id"], "demo_login")
    conn.commit()
    return {
        "access_token": security.make_token(row["id"], row["role"]),
        "token_type": "bearer",
        "role": row["role"],
        "full_name": row["full_name"],
        "expires_in": security.TOKEN_MINUTES * 60,
    }


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

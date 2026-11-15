"""Authentication and authorization helpers.

- Passwords are hashed with bcrypt (cost factor 12). Plain text is never stored.
- Sessions are short-lived HS256 JWTs signed with CARENEXA_SECRET.
- Each action is listed with the roles allowed to perform it.
"""
import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import HTTPException
from fastapi.security import HTTPBearer

ALGORITHM = "HS256"
TOKEN_MINUTES = 30
BCRYPT_ROUNDS = 12

bearer = HTTPBearer(auto_error=False)

PERMISSIONS = {
    "toggle_med": {"senior", "caretaker"},
    "toggle_task": {"caretaker"},
    "add_task": {"caretaker"},
    "add_note": {"doctor", "caretaker"},
    "send_message": {"family", "senior"},
    "raise_sos": {"senior"},
    "ack_sos": {"family", "caretaker", "doctor"},
}


def _secret() -> str:
    key = os.environ.get("CARENEXA_SECRET", "")
    if len(key) < 32:
        raise RuntimeError(
            "CARENEXA_SECRET must be set to at least 32 random characters. "
            "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
        )
    return key


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


# Used when a username does not exist, so unknown users take as long to reject as real ones.
DUMMY_HASH = hash_password("not-a-real-password-used-for-timing")


def make_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(claims, _secret(), algorithm=ALGORITHM)


def decode_token(token: str) -> tuple[int, str]:
    try:
        claims = jwt.decode(token, _secret(), algorithms=[ALGORITHM])
        return int(claims["sub"]), str(claims["role"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Your session has ended. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require(role: str, action: str) -> None:
    if role not in PERMISSIONS[action]:
        raise HTTPException(status_code=403, detail="Your role is not allowed to do this.")

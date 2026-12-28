"""Le passage par Hevy : un cookie au hasard, et le jeton d'accès gardé une heure au plus sous son empreinte."""

import hashlib
import secrets
import time
from contextlib import closing

from app import db

COOKIE = "visit"
LIFE = 3600


def _id(cookie: str) -> str:
    return hashlib.sha256(cookie.encode()).hexdigest()


def start(token: str) -> str:
    cookie, now = secrets.token_urlsafe(32), int(time.time())
    with closing(db.connect()) as conn:
        conn.execute("DELETE FROM visit WHERE expires_at < ?", (now,))
        conn.execute("INSERT INTO visit(id, token, expires_at) VALUES (?, ?, ?)", (_id(cookie), token, now + LIFE))
    return cookie


def token(cookie: str) -> str | None:
    with closing(db.connect()) as conn:
        row = conn.execute(
            "SELECT token FROM visit WHERE id = ? AND expires_at >= ?", (_id(cookie), int(time.time()))
        ).fetchone()
    return row["token"] if row else None


def end(cookie: str) -> None:
    with closing(db.connect()) as conn:
        conn.execute("DELETE FROM visit WHERE id = ?", (_id(cookie),))

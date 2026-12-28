"""D'où vient la courbe : connexion Hevy, lecture des séances en flux, fichier exporté, exemple.

Les séances ne sont jamais écrites sur le serveur : elles entrent, le récit sort, le navigateur le garde.
"""

import json
import logging
import secrets
from collections.abc import AsyncIterator
from datetime import date

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool

from app import config, hevy, visits
from app.courbe import example, sources

router = APIRouter()
STATE = "hevy_state"
MAX_FILE = 15_000_000
log = logging.getLogger("app")


def _back(problem: str) -> RedirectResponse:
    out = RedirectResponse(f"/?problem={problem}", status_code=303)
    out.delete_cookie(STATE, path=hevy.REDIRECT)
    return out


@router.get("/auth/hevy")
def connect():
    if not config.HEVY_CLIENT_ID:
        raise HTTPException(404)
    state = secrets.token_urlsafe(24)
    out = RedirectResponse(hevy.authorize_url(state), status_code=303)
    out.set_cookie(STATE, state, max_age=900, path=hevy.REDIRECT, httponly=True, samesite="lax", secure=config.SECURE)
    return out


@router.get(hevy.REDIRECT)
async def callback(request: Request, code: str = "", state: str = "", error: str = ""):
    if error:
        return _back("refused")
    expected = request.cookies.get(STATE, "")
    if not code or not expected or not secrets.compare_digest(state.encode(), expected.encode()):
        return _back("expired")
    try:
        token = await hevy.exchange(code)
    except hevy.HevyError:
        return _back("hevy")
    out = RedirectResponse("/story?from=hevy", status_code=303)
    out.delete_cookie(STATE, path=hevy.REDIRECT)
    out.set_cookie(
        visits.COOKIE,
        visits.start(token),
        max_age=visits.LIFE,
        path="/api/hevy",
        httponly=True,
        samesite="strict",
        secure=config.SECURE,
    )
    return out


def _dots(workouts: list[dict]) -> list[list]:
    """De quoi faire tomber les séances à l'écran pendant la lecture : le jour et la charge la plus lourde."""
    out = []
    for w in workouts:
        sets = sources.from_hevy([w])
        if sets:
            out.append([sets[0][0].isoformat(), max(s[2] for s in sets)])
    return out


@router.post("/api/hevy")
async def read_hevy(request: Request):
    """Une ligne JSON par page lue chez Hevy, puis le récit complet (ou une erreur) sur la dernière ligne."""
    cookie = request.cookies.get(visits.COOKIE, "")
    token = visits.token(cookie)
    if not token:
        raise HTTPException(401, "Connect with Hevy to read your sessions.")

    async def lines() -> AsyncIterator[str]:
        found = []
        try:
            async for page, done, total in hevy.workouts(token):
                found += page
                yield json.dumps({"dots": _dots(page), "done": done, "total": total}) + "\n"
            story = await run_in_threadpool(lambda: sources.lifts(sources.from_hevy(found)))
            yield json.dumps({"story": story, "workouts": len(found)}) + "\n"
        except hevy.HevyError as e:
            yield json.dumps({"error": str(e)}) + "\n"
            return
        except Exception:  # la réponse est déjà partie en 200 : l'erreur doit voyager dans le flux
            log.exception("Récit impossible à construire")
            yield json.dumps({"error": "Something went wrong on our side. Try again in a minute."}) + "\n"
            return
        visits.end(cookie)

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=headers)


@router.post("/api/file")
async def read_file(request: Request):
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_FILE:
            raise HTTPException(413, "This file is too big for a workout export (15 MB max).")
    try:
        story = await run_in_threadpool(lambda: sources.lifts(sources.from_csv(bytes(raw))))
    except sources.BadFile as e:
        raise HTTPException(422, str(e)) from e
    return JSONResponse({"story": story}, headers={"Cache-Control": "no-store"})


@router.get("/api/example")
def read_example():
    return JSONResponse({"story": sources.lifts(example.sets(date.today()))}, headers={"Cache-Control": "no-cache"})

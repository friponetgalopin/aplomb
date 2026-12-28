"""Hevy : connexion (OAuth 2, code d'autorisation) et lecture des séances.

Lecture seule, une fois par visite. Le jeton de rafraîchissement que Hevy renvoie n'est pas gardé : pour mettre sa
courbe à jour, la personne repasse par Hevy. Quota : 1 000 requêtes par 5 minutes pour tout le serveur.
"""

import asyncio
from collections.abc import AsyncIterator
from urllib.parse import urlencode

import httpx

from app import config

PAGE = 10  # maximum accepté par Hevy
AT_ONCE = 4
MAX_PAGES = 500
WAITS = (1, 3, 8)  # secondes avant de réessayer (trop de requêtes, serveur indisponible)
REDIRECT = "/auth/hevy/callback"


class HevyError(Exception):
    """Le message est montré tel quel à la personne."""


def http() -> httpx.AsyncClient:  # remplacé dans les tests
    return httpx.AsyncClient(timeout=20)


def authorize_url(state: str) -> str:
    query = {
        "client_id": config.HEVY_CLIENT_ID,
        "redirect_uri": config.BASE_URL + REDIRECT,
        "state": state,
    }
    return f"{config.HEVY_SITE}/oauth/authorize?{urlencode(query)}"


async def exchange(code: str) -> str:
    """Code d'autorisation (usage unique, 10 minutes) contre un jeton d'accès (une heure)."""
    body = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": config.HEVY_CLIENT_ID,
        "client_secret": config.HEVY_CLIENT_SECRET,
    }
    try:
        async with http() as client:
            r = await client.post(f"{config.HEVY_SITE}/api/token", data=body)
        token = r.json()["access_token"] if r.status_code == 200 else None
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        token = None
    if not token:
        raise HevyError("Hevy didn't confirm the connection. Try connecting again.")
    return token


async def _page(client: httpx.AsyncClient, token: str, page: int) -> dict:
    for wait in (*WAITS, None):
        try:
            r = await client.get(
                f"{config.HEVY_API}/v1/workouts",
                params={"page": page, "pageSize": PAGE},
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.HTTPError:
            r = None
        if r is not None and r.status_code == 200:
            try:
                return r.json()
            except ValueError as e:
                raise HevyError("Hevy sent something we can't read. Try again in a few minutes.") from e
        if r is not None and r.status_code in (401, 403):
            raise HevyError("Your Hevy connection has expired. Connect again.")
        if r is not None and r.status_code == 404:  # compte sans séance, ou page après la dernière
            return {"workouts": [], "page_count": 0}
        if wait is None or (r is not None and r.status_code != 429 and r.status_code < 500):
            break
        await asyncio.sleep(wait)
    raise HevyError("Hevy isn't answering right now. Try again in a few minutes.")


async def workouts(token: str) -> AsyncIterator[tuple[list[dict], int, int]]:
    """(séances, pages lues, pages en tout), dans l'ordre où Hevy répond."""
    async with http() as client:
        first = await _page(client, token, 1)
        total = min(int(first.get("page_count") or 0), MAX_PAGES)
        yield first.get("workouts") or [], 1, max(total, 1)
        gate = asyncio.Semaphore(AT_ONCE)

        async def read(page: int) -> dict:
            async with gate:
                return await _page(client, token, page)

        tasks = [asyncio.create_task(read(p)) for p in range(2, total + 1)]
        try:
            for done, task in enumerate(asyncio.as_completed(tasks), start=2):
                yield (await task).get("workouts") or [], done, total
        finally:
            for task in tasks:
                task.cancel()

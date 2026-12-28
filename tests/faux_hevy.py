"""Un faux Hevy pour les tests et pour le dev, avec les séances inventées de Sam : consentement, jeton, séances.

En local, sans app Hevy :
  uv run uvicorn tests.faux_hevy:app --port 8099
  APLOMB_HEVY_CLIENT_ID=x APLOMB_HEVY_SITE=http://localhost:8099 APLOMB_HEVY_API=http://localhost:8099 uv run dev
"""

import asyncio
from collections import defaultdict
from datetime import date

from fastapi import FastAPI, Form, Header, HTTPException
from fastapi.responses import RedirectResponse

from app.courbe import example

app = FastAPI()
TOKEN, CODE = "jeton-de-test", "code-de-test"


def workouts() -> list[dict]:
    """Au format de l'API, de la plus récente à la plus ancienne."""
    days = defaultdict(lambda: defaultdict(list))
    for day, name, weight, reps in example.sets(date.today()):
        days[day][name].append({"type": "normal", "weight_kg": weight, "reps": reps})
    return [
        {
            "id": day.isoformat(),
            "title": "Titre privé",
            "start_time": f"{day}T18:00:00+00:00",
            "exercises": [{"title": name, "sets": sets} for name, sets in lifts.items()],
        }
        for day, lifts in sorted(days.items(), reverse=True)
    ]


ALL = workouts()


@app.get("/oauth/authorize")
def authorize(redirect_uri: str, state: str):
    return RedirectResponse(f"{redirect_uri}?code={CODE}&state={state}")


@app.post("/api/token")
def token(code: str = Form()):
    if code != CODE:
        raise HTTPException(400)
    return {"access_token": TOKEN, "refresh_token": "jamais-garde", "expires_in": 3600}


@app.get("/v1/workouts")
async def read(page: int = 1, pageSize: int = 10, authorization: str = Header("")):  # noqa: N803 (nom de l'API)
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(401)
    await asyncio.sleep(0.05)
    start = (page - 1) * pageSize
    return {"page": page, "page_count": -(-len(ALL) // pageSize), "workouts": ALL[start : start + pageSize]}

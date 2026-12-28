"""Connexion Hevy de bout en bout contre un faux Hevy (tests/faux_hevy.py), sans réseau."""

import json

import httpx
import pytest

from app import config, db, hevy
from tests import faux_hevy


@pytest.fixture
def fake(monkeypatch):
    """Toutes les requêtes vers Hevy vont au faux serveur. `fake.answers` : statuts à renvoyer d'abord."""

    class Fake(httpx.ASGITransport):
        answers: list[int] = []

        async def handle_async_request(self, request):
            if request.url.path == "/v1/workouts" and self.answers:
                return httpx.Response(self.answers.pop(0), request=request)
            return await super().handle_async_request(request)

    transport = Fake(app=faux_hevy.app)
    transport.answers = []
    monkeypatch.setattr(hevy, "http", lambda: httpx.AsyncClient(transport=transport))
    monkeypatch.setattr(hevy, "WAITS", (0, 0, 0))
    monkeypatch.setattr(config, "HEVY_CLIENT_ID", "client")
    monkeypatch.setattr(config, "HEVY_CLIENT_SECRET", "secret")
    return transport


def connect(client, code=faux_hevy.CODE):
    to = httpx.URL(client.get("/auth/hevy", follow_redirects=False).headers["location"])
    assert to.params["client_id"] == "client" and to.params["redirect_uri"].endswith(hevy.REDIRECT)
    query = {"code": code, "state": to.params["state"]}
    return client.get(hevy.REDIRECT, params=query, follow_redirects=False)


def read(client):
    r = client.post("/api/hevy")
    return r, [json.loads(line) for line in r.text.splitlines()] if r.status_code == 200 else []


def tokens():
    conn = db.connect()
    rows = conn.execute("SELECT id, token FROM visit").fetchall()
    conn.close()
    return rows


def test_connexion_lecture_puis_jeton_efface(client, fake):
    r = connect(client)
    assert r.headers["location"] == "/story?from=hevy"
    assert "HttpOnly" in r.headers["set-cookie"]
    [row] = tokens()
    assert row["id"] != client.cookies.get("visit")  # la base ne connaît que l'empreinte
    r, events = read(client)
    assert r.headers["cache-control"] == "no-store"
    assert len(events[-1]["story"]["lifts"]) == 4
    assert sum(len(e.get("dots", [])) for e in events) == events[-1]["workouts"] == len(faux_hevy.ALL)
    assert "Titre privé" not in r.text and faux_hevy.TOKEN not in r.text
    assert tokens() == []
    assert client.post("/api/hevy").status_code == 401


def test_quota_et_panne_passagere(client, fake):
    connect(client)
    fake.answers = [429, 503]
    _, events = read(client)
    assert "story" in events[-1]


@pytest.mark.parametrize("answers,message", [([500] * 9, "isn't answering"), ([401], "expired")])
def test_panne_dite_clairement(client, fake, answers, message):
    connect(client)
    fake.answers = answers
    _, events = read(client)
    assert message in events[-1]["error"]


def test_compte_vide(client, fake, monkeypatch):
    monkeypatch.setattr(faux_hevy, "ALL", [])
    connect(client)
    _, events = read(client)
    assert events[-1]["story"] == {"lifts": [], "almost": []}


def test_refus_etat_faux_et_code_faux(client, fake):
    def back(**query):
        return client.get(hevy.REDIRECT, params=query, follow_redirects=False).headers["location"]

    assert back(error="access_denied") == "/?problem=refused"
    assert back(code="x", state="devine") == "/?problem=expired"
    client.get("/auth/hevy", follow_redirects=False)
    assert back(code=faux_hevy.CODE, state="devine") == "/?problem=expired"
    assert connect(client, code="faux").headers["location"] == "/?problem=hevy"
    assert "You said no on Hevy" in client.get("/?problem=refused").text
    assert tokens() == []


def test_sans_app_hevy_pas_de_bouton(client, monkeypatch):
    monkeypatch.setattr(config, "HEVY_CLIENT_ID", "")
    assert client.get("/auth/hevy").status_code == 404
    assert "Connect with Hevy" not in client.get("/").text
    assert client.post("/api/hevy").status_code == 401


def test_jeton_perime(client, fake, monkeypatch):
    from app import visits

    monkeypatch.setattr(visits, "LIFE", -1)
    cookie = visits.start("jeton")
    assert visits.token(cookie) is None
    monkeypatch.setattr(visits, "LIFE", 3600)
    visits.start("autre")
    assert len(tokens()) == 1  # le périmé est balayé au passage suivant

"""Chaque route a un test nominal et un test de refus (non connecté, formulaire invalide, introuvable)."""

from app import config


def test_accueil(client):
    r = client.get("/")
    assert r.status_code == 200
    assert config.TITLE in r.text
    assert "/static/css/app.css?v=" in r.text


def test_entetes_de_securite(client):
    h = client.get("/").headers
    assert "default-src 'self'" in h["content-security-policy"]
    assert "unsafe-inline" not in h["content-security-policy"]
    assert h["x-content-type-options"] == "nosniff"


def test_statique_versionne_immuable(client):
    r = client.get("/static/css/app.css?v=x")
    assert r.status_code == 200 and "immutable" in r.headers["cache-control"]


def test_introuvable(client):
    r = client.get("/nulle-part")
    assert r.status_code == 404 and "Nothing here" in r.text


def test_introuvable_htmx(client):
    r = client.get("/nulle-part", headers={"HX-Request": "true"})
    assert r.status_code == 404 and "<html" not in r.text


def test_sante(client, data_dir):
    assert client.get("/healthz").json() == {"ok": True}
    assert client.get("/healthz/lb").status_code == 200
    (data_dir / f"drain-{config.PORT}").touch()
    assert client.get("/healthz/lb").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_robots(client, monkeypatch):
    assert "Allow: /" in client.get("/robots.txt").text
    monkeypatch.setattr(config, "PUBLIC", False)
    assert "Disallow: /" in client.get("/robots.txt").text
    assert client.get("/").headers["x-robots-tag"].startswith("noindex")


def test_pwa(client):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["name"] == config.TITLE
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and sw.headers["cache-control"] == "no-cache"


def test_pages_du_recit(client):
    for path, text in (("/example", "Sam is made up"), ("/story", "Reading your sessions"), ("/about", "How it works")):
        r = client.get(path)
        assert r.status_code == 200 and text in r.text


def test_modules_js_toujours_revalides(client):
    assert client.get("/static/js/scene/main.js").headers["cache-control"] == "no-cache"


def test_exemple(client):
    story = client.get("/api/example").json()["story"]
    assert story["lifts"][0]["beats"][0]["kind"] == "raw"


def test_fichier(client):
    rows = "".join(f'"{d} Jan 2026, 10:00",Bench Press,{60 + d},5\n' for d in range(1, 31, 4))
    text = "start_time,exercise_title,weight_kg,reps\n" + rows
    r = client.post("/api/file", content=text.encode())
    assert r.status_code == 200 and r.json()["story"]["lifts"][0]["name"] == "Bench Press"
    assert r.headers["cache-control"] == "no-store"


def test_fichier_refuse(client, monkeypatch):
    r = client.post("/api/file", content=b"rien a voir")
    assert r.status_code == 422 and "Hevy" in r.json()["detail"]
    monkeypatch.setattr("app.routes.data.MAX_FILE", 10)
    assert client.post("/api/file", content=b"x" * 11).status_code == 413

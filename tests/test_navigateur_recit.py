"""Le récit dans un vrai navigateur, au format téléphone : dérouler, lire au doigt, changer d'exercice, partager."""

import pytest

from app.tasks import _browser, _server

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def site():
    with _server() as url, sync_api.sync_playwright() as p:
        browser = _browser(p)
        yield url, browser
        browser.close()


@pytest.fixture
def page(site):
    url, browser = site
    context = browser.new_context(viewport={"width": 390, "height": 844}, locale="en-GB", reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.base = url
    yield page
    context.close()
    assert not errors, errors


def test_derouler_lire_partager(page):
    page.goto(page.base + "/example")
    page.wait_for_selector(".is-told")
    page.get_by_role("heading", name="Bench Press, as you logged it").wait_for()
    page.click("#next")
    page.click(".beat:visible button >> nth=0")
    page.get_by_role("heading", name="It's a tie").wait_for()
    page.click("#skip")
    page.wait_for_selector("#share", state="visible")

    page.wait_for_selector("#end-text", state="visible")
    before = page.inner_text("#end-text")
    page.mouse.move(150, 650)
    page.wait_for_selector("#end-more:has-text('Your level around then')")
    page.mouse.move(150, 100)
    page.wait_for_selector("#end-more:has-text('today')")
    assert page.inner_text("#end-text") == before

    page.click("[data-unit=lb]")
    assert "lb" in page.inner_text("#end-title")
    page.select_option("#lifts", index=1)
    page.wait_for_selector("#end-title:has-text('lb')")

    page.click("#share")
    page.wait_for_selector("[data-share=send]:not([disabled])")
    with page.expect_download() as download:
        page.click("[data-share=send]")
    head = download.value.path().read_bytes()[:24]
    assert head[1:4] == b"PNG"
    assert (int.from_bytes(head[16:20]), int.from_bytes(head[20:24])) == (1080, 1920)


def test_fichier_puis_retour_puis_oubli(page):
    page.goto(page.base + "/story")
    page.get_by_role("heading", name="No curve here yet").wait_for()
    page.goto(page.base + "/")
    rows = "".join(f'"{d} Jan 2026, 10:00",Bench Press,{60 + d},5\n' for d in range(1, 31, 4))
    text = "start_time,exercise_title,weight_kg,reps\n" + rows
    page.set_input_files("#file", {"name": "w.csv", "mimeType": "text/csv", "buffer": text.encode()})
    page.wait_for_selector(".is-told")
    page.goto(page.base + "/")
    page.click("#resume")
    page.wait_for_selector("#share", state="visible")  # au retour, droit sur la courbe
    page.click("#menu")
    page.click("#forget")
    page.wait_for_selector("text=Nothing is left on this device")
    assert page.evaluate("localStorage.getItem('aplomb:story')") is None

"""Le moteur : niveau, chapitres, phrases. Les historiques sont inventés ici, jamais tirés d'un vrai compte."""

import json
import math
import random
import re
from datetime import date, timedelta

import pytest

from app.courbe import example
from app.courbe.level import curve, one_rep_max, weight_for
from app.courbe.sources import lifts
from app.courbe.story import Lift, Session

START = date(2025, 1, 6)


def lift(level, days, noise=0.02, seed=1, reps=(1, 3, 5, 8, 12), name="Bench Press (Barbell)") -> Lift:
    rng = random.Random(seed)
    out = []
    for d in days:
        r = rng.choice(reps)
        out.append(
            Session(START + timedelta(days=d), round(weight_for(level(d) * math.exp(rng.gauss(0, noise)), r)), r)
        )
    return Lift(name, out)


def told(x: Lift) -> str:
    return " ".join(b["title"] + " " + b["text"] for b in x.beats())


def test_lourd_et_long_a_egalite():
    assert one_rep_max(100, 1) == pytest.approx(100)
    assert one_rep_max(80, 12) == pytest.approx(115, abs=0.6)
    for reps in (1, 5, 8, 12):
        assert one_rep_max(weight_for(120, reps), reps) == pytest.approx(120, rel=0.005)


def test_la_forme_de_la_seance_ne_bouge_pas_la_courbe():
    x = lift(lambda d: 100, range(0, 200, 5), noise=0)
    lo, hi = min(x.curve.kg(d) for d in range(200)), max(x.curve.kg(d) for d in range(200))
    assert hi / lo < 1.02


def test_une_seance_legere_ne_fait_pas_plonger():
    days = list(range(0, 200, 5))
    maxes = [100.0] * len(days)
    calm = curve(days, maxes)
    for low in ([-1], [-2, -1], [20]):
        bad = maxes[:]
        for i in low:
            bad[i] = 82.0
        assert curve(days, bad).kg(195) > 0.98 * calm.kg(195)
    dropped = curve(days, maxes[:-4] + [82.0] * 4)
    assert dropped.kg(195) < 0.95 * calm.kg(195)


def test_recits_selon_la_forme():
    up = lift(lambda d: 80 * math.exp(0.35 * d / 365), range(0, 365, 5))
    assert {c.kind for c in up.chapters} <= {"climb", "hold"} and up.verdict()["kind"] != "slipping"
    down = lift(lambda d: 110 * math.exp(-0.15 * d / 365), range(0, 365, 5))
    assert [c.kind for c in down.chapters] == ["dip"] and "Sliding down" in told(down)
    flat = lift(lambda d: 100, range(0, 365, 5))
    assert "Rock steady" in told(flat) and "still there" in told(flat)


def test_coupure_et_retour():
    def level(d):
        return 100 if d < 150 else 86 + min(16, (d - 200) * 0.16)

    x = lift(level, [*range(0, 150, 5), *range(200, 365, 5)])
    text = told(x)
    assert "away" in text and "All the way back" in text
    assert "injur" not in text.lower() and "lost" not in text.lower()  # la courbe ne devine jamais la cause


@pytest.mark.parametrize("seed", range(40))
def test_phrases_et_reperes_toujours_valides(seed):
    """Quel que soit l'historique : balises bien formées, jours dans la courbe, aucun trou dans le récit."""
    rng = random.Random(seed)
    days = sorted(rng.sample(range(0, rng.choice([40, 200, 900])), rng.choice([6, 9, 35])))
    if days[-1] - days[0] < 28:
        days[-1] = days[0] + 28
    steps = [rng.gauss(0, 0.05) for _ in range(40)]
    x = lift(lambda d: 60 * math.exp(sum(steps[: d // 25])), [d - days[0] for d in days], noise=0.05, seed=seed)
    data = json.loads(json.dumps(x.payload(), allow_nan=False))
    kinds = [b["kind"] for b in data["beats"]]
    assert kinds[0] == "raw" and kinds[-1] == "end" and len(kinds) <= 14
    for beat in data["beats"]:
        plain = re.sub(r"\[\[(kg:[\d.]+|(diff|gap|set):[\d.]+:[\d.]+)\]\]", "1", beat["title"] + beat["text"])
        assert "[" not in plain and "None" not in plain.replace("None of", "") and "  " not in plain, plain
        assert 0 <= beat.get("from", 0) <= beat.get("to", 0) <= x.end
    assert data["verdict"]["give"] > 0


def test_l_exemple_montre_tout():
    out = lifts(example.sets(date(2026, 12, 28)))
    assert out == lifts(example.sets(date(2026, 12, 28)))
    kinds = {b["kind"] for x in out["lifts"] for b in x["beats"]}
    assert {"quiz", "even", "chapter", "off", "proof", "end"} <= kinds
    assert out["lifts"][0]["name"].startswith("Bench Press")

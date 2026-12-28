"""L'exemple de la page d'accueil : Sam, une personne inventée, seize mois d'entraînement tirés au sort une fois pour
toutes (graine fixe). Les dates sont calées sur aujourd'hui. Mêmes calculs que pour un vrai historique."""

import math
import random
from collections.abc import Callable
from datetime import date, timedelta

from app.courbe.level import weight_for
from app.courbe.sources import Set

DAYS = 480
AWAY = (262, 300)  # cinq semaines sans salle


def _path(points: list[tuple[int, float]]) -> Callable[[int], float]:
    def level(day: int) -> float:
        for (a, x), (b, y) in zip(points, points[1:], strict=False):
            if day <= b:
                k = (day - a) / (b - a)
                return x + (y - x) * k * k * (3 - 2 * k)
        return points[-1][1]

    return level


LIFTS = [  # exercice, niveau en kg à certains jours, écart entre séances, pas de la barre
    ("Bench Press (Barbell)", [(0, 72), (135, 90), (262, 92), (300, 83), (350, 93), (480, 102)], 6, 2.5),
    ("Squat (Barbell)", [(0, 95), (262, 128), (300, 116), (370, 130), (480, 146)], 7, 2.5),
    ("Deadlift (Barbell)", [(0, 120), (240, 158), (300, 150), (480, 176)], 10, 5),
    ("Overhead Press (Barbell)", [(0, 46), (200, 56), (300, 53), (480, 58)], 8, 2.5),
]


def sets(today: date) -> list[Set]:
    rng = random.Random(41)
    start, out = today - timedelta(days=DAYS + 1), []
    for name, points, every, step in LIFTS:
        level, day = _path(points), rng.randint(0, 3)
        while day <= DAYS:
            if not AWAY[0] < day < AWAY[1]:
                light = rng.random() < 0.09
                form = math.exp(rng.gauss(0, 0.02) - (rng.uniform(0.09, 0.18) if light else 0))
                reps = rng.choice([1, 3, 5, 5, 8, 8, 10, 12])
                weight = max(step, round(weight_for(level(day) * form, reps) / step) * step)
                out.append((start + timedelta(days=day), name, weight, reps))
            day += rng.choice([every - 1, every, every + 1])
    return out

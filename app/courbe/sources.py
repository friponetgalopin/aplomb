"""D'où viennent les séances : l'API Hevy, un fichier exporté depuis Hevy, ou l'exemple.

Une source donne des séries (jour, exercice, poids, reps) ; `lifts` en tire les exercices qui ont une courbe.
Titres de séance, notes et descriptions ne sont jamais lus.
"""

import csv
import io
import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from app.courbe.level import MAX_REPS, one_rep_max
from app.courbe.story import MIN_SESSIONS, Lift, Session

Set = tuple[date, str, float, int]

# Poids ajouté ou retiré au poids du corps : la charge notée n'est pas la charge soulevée.
BODYWEIGHT = re.compile(r"assist|asist|unterst|weighted|lest[ée]|lastr|con peso|com peso|gewicht|zavorr", re.I)
BIG = re.compile(
    r"bench|squat|deadlift|overhead press|développé couch|soulevé de terre|press de banca|sentadilla|peso muerto", re.I
)
MIN_KG = 5
LB = 0.45359237
MONTHS = {  # trois ou quatre premières lettres : anglais, français, espagnol, portugais, italien, allemand
    1: "jan janv ene gen",
    2: "feb févr fév fev",
    3: "mar mars mär mrz",
    4: "apr avr abr",
    5: "may mai mag",
    6: "jun juin giu",
    7: "jul juil lug",
    8: "aug août aoû ago",
    9: "sep sept set",
    10: "oct okt out ott",
    11: "nov",
    12: "dec déc dez dic",
}
MONTH = {word: n for n, words in MONTHS.items() for word in words.split()}


class BadFile(ValueError):
    """Le message est montré tel quel à la personne."""


def _usable(name: str, weight: float, reps: float) -> bool:
    return MIN_KG <= weight <= 1000 and 1 <= reps <= MAX_REPS and reps == int(reps) and not BODYWEIGHT.search(name)


def from_hevy(workouts: Iterable[dict]) -> list[Set]:
    out = []
    for w in workouts:
        try:
            day = date.fromisoformat(w["start_time"][:10])
        except (KeyError, TypeError, ValueError):
            continue
        for e in w.get("exercises") or []:
            name = str(e.get("title") or "").strip()
            for s in e.get("sets") or []:
                weight, reps = s.get("weight_kg") or 0, s.get("reps") or 0
                if name and s.get("type") != "warmup" and _usable(name, weight, reps):
                    out.append((day, name, float(weight), int(reps)))
    return out


def _day(text: str) -> date | None:
    """« 26 déc. 2026, 09:05 », « 26 Dec 2026, 09:05 », « Dec 26, 2026 » ou une date ISO."""
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        pass
    year = re.search(r"\b(20\d\d|19\d\d)\b", text)
    day = re.search(r"\b(\d{1,2})\b", text)
    word = re.search(r"[^\W\d_]{3,}", text)
    if not (year and day and word):
        return None
    letters = word[0].lower()
    month = MONTH.get(letters[:4]) or MONTH.get(letters[:3])
    try:
        return date(int(year[0]), month, int(day[0])) if month else None
    except ValueError:
        return None


def _number(text: str | None) -> float:
    try:
        return float((text or "").replace(",", "."))
    except ValueError:
        return 0


def from_csv(raw: bytes) -> list[Set]:
    text = raw.decode("utf-8-sig", errors="replace")
    first = text.split("\n", 1)[0]
    rows = csv.DictReader(io.StringIO(text), delimiter=";" if first.count(";") > first.count(",") else ",")
    columns = set(rows.fieldnames or [])
    pounds = "weight_lbs" in columns
    if not {"start_time", "exercise_title", "reps"} <= columns or not (pounds or "weight_kg" in columns):
        raise BadFile(
            "This doesn't look like a Hevy workout export. In Hevy: Settings, Export & Import Data, Export Workouts."
        )
    out, unread = [], 0
    try:
        for r in rows:
            weight, reps = (
                _number(r["weight_lbs" if pounds else "weight_kg"]) * (LB if pounds else 1),
                _number(r["reps"]),
            )
            name = (r["exercise_title"] or "").strip()
            if r.get("set_type") == "warmup" or not name or not _usable(name, weight, reps):
                continue
            if day := _day(r["start_time"] or ""):
                out.append((day, name, round(weight, 3), int(reps)))
            else:
                unread += 1
    except csv.Error as e:
        raise BadFile("This file is damaged. Export it again from Hevy and retry.") from e
    if unread > len(out):
        raise BadFile("We couldn't read the dates in this file. Set Hevy to English, export again and retry.")
    return out


def sessions(sets: Iterable[Set]) -> dict[str, list[Session]]:
    """Par exercice et par jour, la meilleure série : celle qui vaut le plus sur une rep."""
    best: dict[str, dict[date, Session]] = defaultdict(dict)
    for day, name, weight, reps in sets:
        s, old = Session(day, weight, reps), best[name].get(day)
        if not old or s.max > old.max:
            best[name][day] = s
    return {name: [by_day[d] for d in sorted(by_day)] for name, by_day in best.items()}


def lifts(sets: Iterable[Set]) -> dict:
    """Le récit complet, prêt à partir au navigateur. Le premier exercice est celui qui ouvre l'histoire."""
    by_lift = sessions(sets)
    ready, short = [], []
    for name, s in by_lift.items():
        days = (s[-1].day - s[0].day).days
        if len(s) >= MIN_SESSIONS and days >= 28:
            score = min(len(s), 80) * (1.6 if BIG.search(name) else 1) * min(1, days / 120)
            ready.append((score, name))
        else:
            short.append((len(s), name))
    ready.sort(key=lambda x: (-x[0], x[1]))
    short.sort(key=lambda x: (-x[0], x[1]))
    return {
        "lifts": [Lift(name, by_lift[name]).payload() for _, name in ready[:30]],
        "almost": [{"name": name, "sessions": n, "missing": max(1, MIN_SESSIONS - n)} for n, name in short[:3]],
    }


__all__ = ["BadFile", "from_csv", "from_hevy", "lifts", "one_rep_max", "sessions"]

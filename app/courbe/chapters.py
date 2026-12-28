"""Les chapitres : où la courbe monte, tient, descend, et ce qui s'est passé entre les deux.

Une histoire fausse est pire que pas d'histoire : un chapitre n'existe que si son mouvement dépasse nettement
le bruit des séances. Les seuils sont vérifiés sur des historiques simulés (tests/test_courbe.py).
"""

import math
from dataclasses import dataclass, replace

from app.courbe.level import Curve

SWING = 0.07  # un tournant : la courbe repart d'au moins 7 % dans l'autre sens
HOLD_DAYS, HOLD_MOVE, HOLD_RANGE = 84, 0.012, 0.03  # un palier : 12 semaines sans bouger de plus de 3 %
HOLD_MISSING = 0.055  # dans une montée : au moins 5,5 % de progrès manquants par rapport au reste
BREAK_DAYS = 28  # une coupure : quatre semaines sans l'exercice


@dataclass(frozen=True)
class Chapter:
    kind: str  # climb, hold, dip
    a: int
    b: int
    start: float  # kg
    end: float
    off: tuple[int, int] | None = None  # coupure pendant une baisse : dernière séance, reprise

    @property
    def change(self) -> float:
        return math.log(self.end / self.start)


def _turns(c: Curve) -> list[int]:
    """Indices des extrêmes séparés par un aller d'au moins SWING, bouts compris."""
    v, turns, low, high, way = c.mean, [0], 0, 0, 0
    for i in range(1, len(v)):
        if way >= 0 and v[i] > v[high]:
            high = i
        if way <= 0 and v[i] < v[low]:
            low = i
        if way >= 0 and v[high] - v[i] >= SWING:
            if high:
                turns.append(high)
            way, low = -1, i
        elif way <= 0 and v[i] - v[low] >= SWING:
            if low:
                turns.append(low)
            way, high = 1, i
    if turns[-1] != len(v) - 1:
        turns.append(len(v) - 1)
    return turns


def _hold(c: Curve, i: int, j: int) -> tuple[int, int] | None:
    """Le plus long palier entre deux indices. Dans une montée, il faut en plus qu'il manque vraiment les kilos
    que le reste de la montée laissait attendre : une progression régulière a toujours des semaines plates."""
    best, total, span = None, abs(c.mean[j] - c.mean[i]), c.days[j] - c.days[i]
    for a in range(i, j):
        low = high = c.mean[a]
        for b in range(a + 1, j + 1):
            low, high = min(low, c.mean[b]), max(high, c.mean[b])
            if high - low > HOLD_RANGE:
                break
            length = c.days[b] - c.days[a]
            move = abs(c.mean[b] - c.mean[a])
            pace = (total - move) / max(span - length, 1) if span - length >= 21 else 0
            missing = total < HOLD_RANGE or pace * length - move >= HOLD_MISSING
            if (
                move <= HOLD_MOVE
                and missing
                and length >= HOLD_DAYS
                and (not best or length > c.days[best[1]] - c.days[best[0]])
            ):
                best = (a, b)
    return best


def _split(c: Curve, i: int, j: int) -> list[tuple[str, int, int]]:
    """Découpe un aller en montées (ou baisses) et paliers."""
    if j <= i:
        return []
    found = _hold(c, i, j)
    if not found:
        change = c.mean[j] - c.mean[i]
        kind = "climb" if change > 0.035 else "dip" if change < -0.035 else "hold"
        return [(kind, i, j)]
    a, b = found
    return [*_split(c, i, a), ("hold", a, b), *_split(c, b, j)]


def _merge(c: Curve, parts: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Recolle les morceaux trop petits pour être racontés, puis les voisins de même sens."""
    out: list[tuple[str, int, int]] = []
    for kind, a, b in parts:
        tiny = c.days[b] - c.days[a] < 21 or (kind != "hold" and abs(c.mean[b] - c.mean[a]) < 0.035)
        if out and (tiny or kind == out[-1][0]):
            out[-1] = (out[-1][0], out[-1][1], b)
        elif tiny and not out and len(parts) > 1:
            out.append(("tiny", a, b))
        elif out and out[-1][0] == "tiny":
            out[-1] = (kind, out[-1][1], b)
        else:
            out.append((kind, a, b))
    return out


def chapters(days: list[int], c: Curve) -> list[Chapter]:
    if c.days[-1] - c.days[0] < 42:
        return []
    turns = _turns(c)
    parts = [p for i, j in zip(turns, turns[1:], strict=False) for p in _split(c, i, j)]
    found = []
    for kind, i, j in _merge(c, parts):
        if kind == "tiny":
            kind = "hold"
        found.append(Chapter(kind, c.days[i], c.days[j], c.kg(c.days[i]), c.kg(c.days[j])))
    gaps = [(a, b) for a, b in zip(days, days[1:], strict=False) if b - a >= BREAK_DAYS]
    out = []
    for ch in found:
        if ch.kind == "dip":
            inside = [g for g in gaps if g[0] >= ch.a - 21 and g[0] < ch.b and g[1] <= ch.b + 21]
            if inside:
                ch = replace(ch, off=max(inside, key=lambda g: g[1] - g[0]))
        out.append(ch)
    return out


def breaks(days: list[int]) -> list[tuple[int, int]]:
    return [(a, b) for a, b in zip(days, days[1:], strict=False) if b - a >= BREAK_DAYS]


@dataclass(frozen=True)
class Now:
    kind: str  # climbing, holding, slipping, unclear
    since: int
    change: float  # log
    give: float  # marge du niveau actuel, en log (8 chances sur 10)


def now(c: Curve) -> Now:
    """Où en est-on ? Le mouvement des dix dernières semaines, comparé à ce que le bruit permet d'affirmer."""
    end = c.days[-1]
    since = max(c.days[0], end - 70)
    change = c.mean[-1] - c.at(since)
    doubt = math.hypot(c.sd[-1], c.at(since, c.sd)) * 0.95
    kind = (
        "holding"
        if abs(change) < 0.015
        else "unclear"
        if abs(change) < doubt
        else "climbing"
        if change > 0
        else "slipping"
    )
    return Now(kind, since, change, 1.28 * c.sd[-1])

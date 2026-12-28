"""Le niveau : ce que la personne vaut sur une rep, estimé jour après jour malgré des séances très différentes.

Tout est calculé en logarithme : un écart de 0,03 vaut 3 %, que l'on soulève 40 ou 200 kg.
"""

import math
from dataclasses import dataclass

DRIFT = 0.2  # ampleur d'un changement de niveau sur un an (écart-type, 20 %)
NOISE = 0.035  # écart habituel entre une séance poussée et le niveau (3,5 %)
LIGHT_SHARE, LIGHT_SCALE = 0.15, 0.10  # part des séances volontairement légères, et de combien elles descendent
MAX_REPS = 15  # au-delà, une série longue ne dit plus grand-chose du maximum


def one_rep_max(weight: float, reps: int) -> float:
    """Charge équivalente sur une rep (kg). Formule où les reps coûtent moins cher aux charges lourdes."""
    return weight * (1 + (reps - 1) ** 0.85 / (-2.55 + 4.58 * math.log(weight)))


def weight_for(max_kg: float, reps: int) -> float:
    """L'inverse : quelle barre pour `reps` reps quand on vaut `max_kg` sur une."""
    low, high = 5.0, max_kg
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (mid, high) if one_rep_max(mid, reps) < max_kg else (low, mid)
    return low


@dataclass
class Curve:
    days: list[int]  # une valeur par semaine, plus le dernier jour
    mean: list[float]  # log du niveau
    sd: list[float]
    pending: int  # séances basses en fin d'historique, pas encore confirmées (0, 1 ou 2)

    def at(self, day: float, values: list[float] | None = None) -> float:
        d, v = self.days, values or self.mean
        if day <= d[0]:
            return v[0]
        for i in range(1, len(d)):
            if day <= d[i]:
                return v[i - 1] + (v[i] - v[i - 1]) * (day - d[i - 1]) / (d[i] - d[i - 1])
        return v[-1]

    def kg(self, day: float) -> float:
        return math.exp(self.at(day))


def _smooth(
    days: list[float], obs: dict[float, tuple[float, float]], centre: float
) -> dict[float, tuple[float, float]]:
    """Filtre de Kalman puis lissage arrière d'une marche aléatoire. obs : jour -> (valeur, variance)."""
    mean, var, last = centre, 0.09 + DRIFT**2 * 30 / 365, days[0]
    forward = []
    for day in days:
        var += DRIFT**2 * (day - last) / 365
        last, prior = day, (mean, var)
        if day in obs:
            value, noise = obs[day]
            gain = var / (var + noise)
            mean, var = mean + gain * (value - mean), var * (1 - gain)
        forward.append((prior, (mean, var)))
    out = {days[-1]: (mean, var)}
    for i in range(len(days) - 2, -1, -1):
        (_, (m, v)), ((pm, pv), _) = forward[i], forward[i + 1]
        back = v / pv
        mean, var = m + back * (mean - pm), v + back**2 * (var - pv)
        out[days[i]] = (mean, var)
    return out


def _fit(days: list[int], y: list[float], at: list[float]) -> dict[float, tuple[float, float]]:
    """Niveau aux jours `at`. Une séance très en dessous compte peu : on peut avoir choisi d'y aller doucement,
    alors qu'on ne soulève jamais plus que ce qu'on vaut."""
    centre = sorted(y)[len(y) // 2]
    weights = [1.0] * len(y)
    grid = sorted({float(d) for d in days} | {float(a) for a in at})
    for _ in range(25):
        obs = {float(d): (v, NOISE**2 / w) for d, v, w in zip(days, y, weights, strict=True)}
        fit = _smooth(grid, obs, centre)
        new = []
        for d, v in zip(days, y, strict=True):
            r = v - fit[float(d)][0]
            normal = math.exp(-0.5 * (r / NOISE) ** 2) / (NOISE * 2.5066)
            light = (math.exp(r / LIGHT_SCALE) if r < 0 else 0) / LIGHT_SCALE + 0.02 / LIGHT_SCALE
            share = (1 - LIGHT_SHARE) * normal / ((1 - LIGHT_SHARE) * normal + LIGHT_SHARE * light)
            new.append(min(1.0, max(0.03, share)))
        change = max(abs(a - b) for a, b in zip(new, weights, strict=True))
        weights = [(a + b) / 2 for a, b in zip(new, weights, strict=True)]
        if change < 1e-3:
            break
    return fit


def curve(days: list[int], maxes: list[float]) -> Curve:
    """Courbe hebdomadaire. Une ou deux séances basses à la toute fin restent « à confirmer » : la courbe ne
    descend qu'à la troisième, sinon une reprise en douceur passerait pour une chute."""
    y = [math.log(m) for m in maxes]
    n = len(days)

    def all_below(count: int) -> bool:
        fit = _fit(days[:-count], y[:-count], days[-count:])
        return all(v < fit[float(d)][0] - 0.06 for d, v in zip(days[-count:], y[-count:], strict=True))

    pending = 0
    if n > 7 and all_below(3):
        pending = 0
    elif n >= 6 and all_below(2):
        pending = 2
    elif n >= 5 and all_below(1):
        pending = 1
    used = n - pending
    grid = [*range(days[0], days[-1], 7), days[-1]]
    fit = _fit(days[:used], y[:used], grid)
    raw = [fit[float(g)][0] for g in grid]
    # adoucit le trait sans déplacer les tournants (noyau de 10 jours)
    mean = []
    for g in grid:
        k = [math.exp(-0.5 * ((g - h) / 10) ** 2) for h in grid]
        mean.append(sum(a * b for a, b in zip(k, raw, strict=True)) / sum(k))
    return Curve(grid, mean, [math.sqrt(fit[float(g)][1]) for g in grid], pending)

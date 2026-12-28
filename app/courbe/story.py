"""Des chapitres au récit : quels écrans, dans quel ordre, avec quelles phrases.

Les poids partent en balises ([[kg:88.1]], [[diff:88.1:115.2]], [[set:80:12]]) : le navigateur les écrit en kilos ou
en livres sans redemander le récit. Une règle d'écriture : la phrase décrit la courbe, elle ne devine jamais la
cause (pas de « blessure », de « flemme » ou de « bonne méthode »).
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

from app.courbe import chapters as ch
from app.courbe.level import Curve, curve, one_rep_max, weight_for

MIN_SESSIONS = 6  # en dessous, deux ou trois séances décideraient de toute la courbe
MAX_CHAPTERS = 4
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


@dataclass(frozen=True)
class Session:
    day: date
    weight: float
    reps: int

    @property
    def max(self) -> float:
        return one_rep_max(self.weight, self.reps)


def count(n: int, unit: str) -> str:
    return f"{WORDS[n] if n < len(WORDS) else n} {unit}{'' if n == 1 else 's'}"


def span(days: int) -> str:
    if days < 60:
        return count(max(1, round(days / 7)), "week")
    months = round(days / 30.4)
    if months < 21:
        return "a year" if months == 12 else count(months, "month")
    years = months / 12
    return count(round(years), "year") if abs(years - round(years)) < 0.2 else f"{years:.1f} years"


def kg(x: float) -> str:
    return f"[[kg:{x:.2f}]]"


def diff(a: float, b: float) -> str:
    return f"[[diff:{a:.2f}:{b:.2f}]]"


def lifted(s: Session) -> str:
    return f"[[set:{s.weight:g}:{s.reps}]]"


class Lift:
    """Un exercice : ses séances, sa courbe, et les écrans qui le racontent."""

    def __init__(self, name: str, sessions: list[Session]):
        self.name, self.sessions = name, sessions
        self.day0 = sessions[0].day
        self.days = [(s.day - self.day0).days for s in sessions]
        self.end = self.days[-1]
        self.curve: Curve = curve(self.days, [s.max for s in sessions])
        self.chapters = ch.chapters(self.days, self.curve)
        self.now = ch.now(self.curve)
        self.short = self.name.split("(")[0].strip()

    # --- dates en toutes lettres

    def date(self, day: int, year: bool = False) -> str:
        d = self.day0 + timedelta(days=day)
        year = year or self.end - day > 330
        return f"{d.day}\u00a0{d:%b}{f'\u00a0{d.year}' if year else ''}"

    def month(self, day: int) -> str:
        d = self.day0 + timedelta(days=day)
        far = self.end - day > 330
        return f"{d:%B} {d.year}" if far else f"{d:%B}"

    # --- faits

    def twins(self) -> tuple[int, int] | None:
        """Deux séances proches, au même niveau, qui n'en ont pas l'air : une barre lourde, une série longue."""
        best, found = 0.0, None
        for i, a in enumerate(self.sessions):
            for j in range(i + 1, len(self.sessions)):
                b = self.sessions[j]
                if self.days[j] - self.days[i] > 21:
                    break
                gap = abs(math.log(a.weight / b.weight))
                if gap < 0.15 or abs(math.log(a.max / b.max)) > 0.02 or max(a.reps, b.reps) > 12:
                    continue
                score = gap + 0.1 * self.days[j] / max(self.end, 1) + (0.08 if a.weight > b.weight else 0)
                if score > best:
                    best, found = score, (i, j)
        return found

    def off_day(self) -> int | None:
        """La séance légère la plus nette que la courbe a encaissée sans bouger."""
        best, found = -0.09, None
        for i in range(4, len(self.sessions) - 3):
            day, low = self.days[i], math.log(self.sessions[i].max) - self.curve.at(self.days[i])
            calm = abs(self.curve.at(day + 14) - self.curve.at(day - 14)) < 0.03
            near_break = any(b - 1 <= day <= b + 28 for _, b in ch.breaks(self.days))
            if low < best and calm and not near_break and low > -0.35:
                best, found = low, i
        return found

    def then_and_now(self) -> int | None:
        """La preuve sans formule : l'ancien maximum estimé, soulevé plus tard pour plusieurs reps."""
        start = self.curve.kg(0)
        found = [
            i for i, s in enumerate(self.sessions) if s.weight >= round(start) and s.reps >= 3 and self.days[i] >= 60
        ]

        def rank(i: int) -> tuple:
            return self.sessions[i].reps, self.sessions[i].weight, abs(self.days[i] - 365) <= 3, i

        return max(found, key=rank, default=None)

    # --- écrans

    def beat(self, kind: str, title: str, text: str, **more) -> dict:
        return {"kind": kind, "title": title, "text": text, **more}

    def opening(self) -> list[dict]:
        n = len(self.sessions)
        out = [
            self.beat(
                "raw",
                f"{self.short}, as you logged it",
                f"{n} sessions in {span(self.end)}. One day you're up, the next you're down.",
            )
        ]
        if pair := self.twins():
            a, b = (self.sessions[i] for i in pair)
            apart = self.days[pair[1]] - self.days[pair[0]]
            when = f"{count(apart, 'day').capitalize()} later"
            out.append(
                self.beat(
                    "quiz",
                    "Which one is stronger?",
                    f"{self.date(self.days[pair[0]])}: {lifted(a)}. {when}: {lifted(b)}.",
                    pair=pair,
                    choices=[lifted(a), lifted(b)],
                )
            )
            light, heavy = sorted((a, b), key=lambda s: s.weight)
            even = f"about as hard as {lifted(heavy)}" if heavy.reps > 1 else f"worth about {kg(heavy.weight)} once"
            out.append(
                self.beat(
                    "even", "It's a tie", f"{lifted(light)} is {even}. So we put them at the same height.", pair=pair
                )
            )
        out.append(
            self.beat(
                "line",
                "Now it lines up",
                "The zigzag was the kind of session you did. This line is how strong you were.",
            )
        )
        start = kg(self.curve.kg(0))
        out.append(
            self.beat(
                "start",
                "Back to day one",
                f"{self.date(0, year=True)}. The most you could lift once: about {start}.",
                to=0,
            )
        )
        return out

    @staticmethod
    def worth(c: ch.Chapter) -> bool:
        return c.kind != "hold" or c.b - c.a >= 42

    def told(self) -> list[ch.Chapter]:
        """Les chapitres qui méritent un écran : les plus grands mouvements, dans l'ordre du temps."""
        weight = {"climb": 1.0, "dip": 1.3, "hold": 0.0}
        ranked = sorted(
            filter(self.worth, self.chapters),
            key=lambda c: abs(c.change) * weight[c.kind] + (c.b - c.a) / 3000,
            reverse=True,
        )
        return sorted(ranked[:MAX_CHAPTERS], key=lambda c: c.a)

    def chapter(self, c: ch.Chapter, before: ch.Chapter | None, after: ch.Chapter | None) -> dict:
        size, length = diff(c.start, c.end), span(c.b - c.a)
        more = {"from": c.a, "to": c.b, "mood": c.kind}
        if c.kind == "climb":
            if before and before.kind == "dip":
                peak = before.start
                back = next((d for d in range(c.a, c.b + 1) if self.curve.kg(d) >= peak), None)
                if back:
                    text = f"{size} in {length}. By {self.date(back)} you're past where you were before the drop."
                    return self.beat("chapter", "All the way back", text, mark=[before.a, back], **more)
                return self.beat("chapter", "Coming back", f"{size} in {length}, one session at a time.", **more)
            if not before and c.change > 0.12 and c.b - c.a < 300:
                return self.beat(
                    "chapter", "The big jump", f"{size} in {length}. The first months often do that.", **more
                )
            title = "Moving again" if before and before.kind == "hold" and self.worth(before) else "Climbing"
            return self.beat("chapter", title, f"{size} in {length}. From {kg(c.start)} to {kg(c.end)}.", **more)
        if c.kind == "dip":
            if c.off:
                off = c.off[1] - c.off[0]
                far = self.end - c.off[0] > 330
                gone = f"None of this lift from {self.date(c.off[0], far)} to {self.date(c.off[1], far)}."
                text = f"{gone} You come back [[gap:{c.end:.2f}:{c.start:.2f}]] lower."
                return self.beat("chapter", f"{span(off).capitalize()} away", text, **more)
            text = f"{size} in {length}. No single bad day, just a slope."
            return self.beat("chapter", "Sliding down", text, **more)
        where = f"From {self.month(c.a)} to {self.month(c.b)}"
        if not after and not before:
            return self.beat("chapter", "Rock steady", f"{where}, you stay around {kg(c.end)}.", **more)
        if not after:
            kept = "" if before.kind == "dip" else " You kept what you built."
            return self.beat("chapter", "Holding on", f"{where}, the line stays around {kg(c.end)}.{kept}", **more)
        close = " Keep scrolling." if after.kind == "climb" else ""
        still = abs(c.change) < 0.015
        where += ", the line stays around " if still else f", the line hardly moves: {kg(c.start)}, then "
        return self.beat("chapter", "A slower stretch", f"{where}{kg(c.end)}.{close}", **more)

    def beats(self) -> list[dict]:
        out = self.opening()
        for c in self.told():
            out.append(self.chapter(c, *self.around(c)))
            if (off := self.off_day()) is not None and c.a <= self.days[off] <= c.b and len(self.sessions) >= 15:
                text = f"{self.date(self.days[off])}: {lifted(self.sessions[off])}. The line barely shivers."
                text += " One light session doesn't undo months of work."
                out.append(self.beat("off", "An off day", text, session=off, to=c.b))
        proof = self.then_and_now()
        if rising := self.rising_floor():
            levels = ", then ".join(kg(self.curve.kg(d)) for d in rising)
            text = f"Look at where you start again each time: {levels}. You never fall all the way back."
            out.append(self.beat("floor", "Not back to zero", text, days=rising, to=self.end))
        elif proof is not None and self.curve.mean[-1] - self.curve.mean[0] > 0.08:
            s, day = self.sessions[proof], self.days[proof]
            text = f"{self.date(0, year=True)}: {kg(self.curve.kg(0))} was about your max."
            text += f" {self.date(day, year=True)}: you lift {lifted(s)}."
            title = "One year apart" if abs(day - 365) <= 3 else "Your old max, for reps"
            out.append(self.beat("proof", title, text, session=proof, to=day))
        out.append(self.ending())
        return out

    def around(self, c: ch.Chapter) -> tuple[ch.Chapter | None, ch.Chapter | None]:
        i = self.chapters.index(c)
        return (self.chapters[i - 1] if i else None), (self.chapters[i + 1] if i + 1 < len(self.chapters) else None)

    def rising_floor(self) -> list[int] | None:
        lows = [0] + [c.b for c in self.chapters if c.kind == "dip" and c.b < self.end]
        levels = [self.curve.kg(d) for d in lows]
        return lows if len(lows) >= 3 and all(b > a * 1.005 for a, b in zip(levels, levels[1:], strict=False)) else None

    def ending(self) -> dict:
        a, b = self.curve.kg(0), self.curve.kg(self.end)
        moved, length = abs(math.log(b / a)) > 0.03, span(self.end)
        if not moved:
            return self.beat("end", f"{kg(b)}, still there", f"{self.short}, after {length}.", to=self.end)
        title = f"{diff(a, b)} in {length}" if b > a else f"{kg(b)} today"
        return self.beat("end", title, f"{self.short}, from {kg(a)} to {kg(b)} in {length}.", to=self.end)

    def verdict(self) -> dict:
        n, end = self.now, self.curve.kg(self.end)
        size, length = diff(self.curve.kg(n.since), end), span(self.end - n.since)
        text = {
            "climbing": f"You're climbing: {size} in the last {length}.",
            "slipping": f"You're drifting down: {size} in the last {length}.",
            "holding": f"You're holding steady over the last {length}.",
            "unclear": f"Too close to call over the last {length}. A few more sessions will tell.",
        }[n.kind]
        kind = n.kind
        if sum(d > self.end - 70 for d in self.days) < 3:  # une ou deux séances ne font pas une tendance
            kind, text = "unclear", "Too few sessions lately to say where the line is heading."
        elif self.curve.pending:
            lighter = "Your last session was" if self.curve.pending == 1 else "Your last two were"
            text = f"{lighter} lighter than usual. It takes three to move the line."
        return {"kind": kind, "text": text, "give": round(end * (math.exp(n.give) - 1), 2)}

    def payload(self) -> dict:
        end = self.curve.kg(self.end)
        return {
            "name": self.name,
            "short": self.short,
            "day0": self.day0.isoformat(),
            "sessions": [[d, s.weight, s.reps, round(s.max, 2)] for d, s in zip(self.days, self.sessions, strict=True)],
            "curve": [[d, round(math.exp(m), 2)] for d, m in zip(self.curve.days, self.curve.mean, strict=True)],
            "chapters": [{"kind": c.kind, "a": c.a, "b": c.b} for c in self.chapters],
            "beats": self.beats(),
            "verdict": self.verdict(),
            "same_as": [[r, round(weight_for(end, r), 2)] for r in (3, 5, 8, 10)],
        }

"""Séances venues d'un fichier ou de l'API : ce qu'on lit, ce qu'on écarte, ce qu'on refuse."""

from datetime import date

import pytest

from app.courbe.sources import BadFile, _day, from_csv, from_hevy, lifts, sessions

HEAD = "title,start_time,exercise_title,set_type,weight_kg,reps\n"


@pytest.mark.parametrize(
    "text,day",
    [
        ("26 déc. 2026, 09:05", date(2026, 12, 26)),
        ("6 août 2026, 18:00", date(2026, 8, 6)),
        ("1 févr. 2026, 7:00", date(2026, 2, 1)),
        ("3 juil. 2026, 7:00", date(2026, 7, 3)),
        ("3 juin 2026, 7:00", date(2026, 6, 3)),
        ("26 Dec 2026, 09:05", date(2026, 12, 26)),
        ("Mar 4, 2026, 9:05 PM", date(2026, 3, 4)),
        ("4 März 2026, 09:05", date(2026, 3, 4)),
        ("2026-03-04 10:00:00", date(2026, 3, 4)),
        ("31 Feb 2026", None),
        ("", None),
    ],
)
def test_dates(text, day):
    assert _day(text) == day


def test_csv_garde_la_meilleure_serie():
    rows = [
        'A,"5 Jan 2026, 10:00",Squat (Barbell),warmup,200,1',
        'A,"5 Jan 2026, 10:00",Squat (Barbell),normal,80,12',
        'A,"5 Jan 2026, 10:00",Squat (Barbell),normal,100,1',
        'A,"5 Jan 2026, 10:00",Squat (Barbell),normal,60,30',
        'A,"5 Jan 2026, 10:00",Pull Up (Weighted),normal,20,5',
        'A,"5 Jan 2026, 10:00",Plank,normal,,',
    ]
    found = sessions(from_csv((HEAD + "\n".join(rows)).encode()))
    assert list(found) == ["Squat (Barbell)"]
    [best] = found["Squat (Barbell)"]
    assert (best.weight, best.reps) == (80, 12)


def test_csv_en_livres_et_point_virgule():
    text = 'start_time;exercise_title;weight_lbs;reps\n"5 Jan 2026";Bench;225;5\n'
    [(_, _, weight, _)] = from_csv(b"\xef\xbb\xbf" + text.encode())
    assert weight == pytest.approx(102.06, abs=0.01)


@pytest.mark.parametrize(
    "raw", [b"", b"a,b\n1,2\n", b"\x00\xff\x89PNG", (HEAD + "A,hier,Bench,normal,80,5\n").encode()]
)
def test_fichier_refuse(raw):
    with pytest.raises(BadFile) as e:
        from_csv(raw)
    assert "Hevy" in str(e.value)


def test_hevy_ignore_ce_qui_manque():
    good = {"title": "Bench", "sets": [{"type": "normal", "weight_kg": 80, "reps": 5}, {"weight_kg": None, "reps": 5}]}
    data = [{}, {"start_time": "2026-01-05T10:00:00+00:00", "exercises": [good, {"title": None, "sets": None}]}]
    assert from_hevy(data) == [(date(2026, 1, 5), "Bench", 80.0, 5)]


def test_trop_peu_de_seances():
    out = lifts([(date(2026, 1, d), "Bench", 80.0, 5) for d in (1, 3, 5)])
    assert out == {"lifts": [], "almost": [{"name": "Bench", "sessions": 3, "missing": 3}]}
    assert lifts([]) == {"lifts": [], "almost": []}

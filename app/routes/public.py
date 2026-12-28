"""Pages publiques : l'accueil, le récit (le même écran pour l'exemple et pour ses propres séances), la notice."""

from fastapi import APIRouter, Request

from app import config
from app.web import render

router = APIRouter()

PROBLEMS = {
    "refused": "You said no on Hevy, so nothing was read. You can still look at Sam's curve, or use a file.",
    "expired": "The connection took too long. Try again.",
    "hevy": "Hevy didn't confirm the connection. Try again in a minute.",
}


@router.get("/")
def home(request: Request, problem: str = ""):
    return render(request, "index.html", problem=PROBLEMS.get(problem), hevy=bool(config.HEVY_CLIENT_ID))


@router.get("/story")
def story(request: Request):
    return render(request, "story.html", source="mine", hevy=bool(config.HEVY_CLIENT_ID))


@router.get("/example")
def example(request: Request):
    return render(request, "story.html", source="example", hevy=bool(config.HEVY_CLIENT_ID))


@router.get("/about")
def about(request: Request):
    return render(request, "about.html", hevy=bool(config.HEVY_CLIENT_ID))

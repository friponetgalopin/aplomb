"""Configuration : uniquement des variables d'environnement APLOMB_*, avec des défauts pour le dev.

En prod, stack-deploy les pose dans l'unité systemd (DATA_DIR, PORT, BASE_URL) ;
les secrets applicatifs vont dans /home/aplomb/env (voir la référence deploy du skill).
"""

import os
from pathlib import Path
from zoneinfo import ZoneInfo

PREFIX = "APLOMB_"


def env(name: str, default: str = "") -> str:
    return os.environ.get(PREFIX + name, default)


TITLE = "Aplomb"
DATA_DIR = Path(env("DATA_DIR", "data"))
DB_PATH = DATA_DIR / "aplomb.sqlite3"
HOST = env("HOST", "127.0.0.1")
PORT = int(env("PORT", "8000"))
BASE_URL = env("BASE_URL", f"http://localhost:{PORT}")
SECURE = BASE_URL.startswith("https://")  # cookies Secure + HSTS seulement en HTTPS
TZ = ZoneInfo(env("TZ", "Europe/Paris"))
PUBLIC = env("PUBLIC", "1") == "1"  # 0 = interne : robots Disallow + X-Robots-Tag noindex

# Connexion Hevy. Sans identifiant d'application, le bouton de connexion n'apparaît pas (exemple et fichier seulement).
HEVY_CLIENT_ID = env("HEVY_CLIENT_ID")
HEVY_CLIENT_SECRET = env("HEVY_CLIENT_SECRET")
HEVY_SITE = env("HEVY_SITE", "https://hevy.com")  # remplacés par un faux Hevy dans les tests
HEVY_API = env("HEVY_API", "https://api.hevyapp.com")

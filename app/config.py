from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)

DATASET_FILES = {"law": "law_firm.md", "homeservices": "home_services.md"}
ALIASES = {"law": "law", "legal": "law", "harbor": "law", "firm": "law",
           "homeservices": "homeservices", "home": "homeservices", "brightpath": "homeservices", "hvac": "homeservices"}
LOCALES = ("en", "es")


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def flag(name: str, default: str = "0") -> bool:
    return env(name, default).lower() in {"1", "true", "yes", "si"}


def int_env(name: str, default: int) -> int:
    try:
        return int(env(name, str(default)))
    except ValueError:
        return default


def data_dir() -> Path:
    raw = env("DATA_DIR")
    return Path(raw) if raw else BASE_DIR / "data"


def dataset_name() -> str:
    """Id del negocio. Alias conocidos, o cualquier data/<nombre>.md (cliente nuevo = archivo nuevo)."""
    raw = env("DEMO_DATASET", "law").lower()
    key = raw.replace("-", "").replace("_", "")
    if key in ALIASES:
        return ALIASES[key]
    if env("FAQ_PATH") or (data_dir() / f"{raw}.md").exists():
        return re.sub(r"[^a-z0-9]", "", raw)[:20] or "custom"
    return "law"


def faq_path() -> Path:
    raw = env("FAQ_PATH")
    if raw:
        return Path(raw)
    name = dataset_name()
    if name in DATASET_FILES:
        return data_dir() / DATASET_FILES[name]
    return data_dir() / f"{env('DEMO_DATASET').lower()}.md"


def default_locale() -> str:
    v = env("DEFAULT_LOCALE", "en").lower()
    return v if v in LOCALES else "en"


def timezone() -> str:
    return env("TIMEZONE", "America/Chicago")


def slot_minutes() -> int:
    return max(10, int_env("SLOT_MINUTES", 30))


def exports_dir() -> Path:
    raw = env("EXPORT_DIR")
    return Path(raw) if raw else BASE_DIR / "data" / "exports"


def database_url() -> str:
    url = env("DATABASE_URL")
    if not url:
        return f"sqlite:///{BASE_DIR / 'data' / 'app.db'}"
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url

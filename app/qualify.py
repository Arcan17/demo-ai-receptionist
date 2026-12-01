"""Helpers de parseo para el FSM de calificacion (EN/ES)."""
from __future__ import annotations

import re

from .textutil import normalize

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
YES = {"yes", "y", "yeah", "yep", "correct", "right", "confirm", "ok", "okay", "sure", "si", "correcto", "confirmo", "claro", "sip"}
NO = {"no", "nope", "n", "incorrecto", "negativo", "nel"}
SKIP = {"skip", "omitir", "saltar", "pass", "prefiero no", "no gracias", "no thanks"}
CANCEL = ["cancel", "never mind", "nevermind", "forget it", "cancelar", "olvidalo", "olvídalo", "salir", "mejor no", "stop"]
EMAIL_ONLY = ["email me", "have someone email", "just email", "someone email", "por correo", "escriban", "que me escriban",
              "no slot", "no time", "correo"]


def has_phrase(phrase: str, norm: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(normalize(phrase))}(?![a-z0-9])", norm) is not None


def parse_email(text: str) -> str | None:
    m = EMAIL_RE.search(text or "")
    return m.group(0).lower() if m else None


def is_yes(norm: str) -> bool:
    w = norm.split()
    return bool(w) and w[0] in YES


def is_no(norm: str) -> bool:
    w = norm.split()
    return bool(w) and w[0] in NO


def is_skip(norm: str) -> bool:
    return any(has_phrase(s, norm) for s in SKIP)


def is_cancel(norm: str) -> bool:
    return any(has_phrase(c, norm) for c in CANCEL)


def wants_email_only(norm: str) -> bool:
    return any(has_phrase(p, norm) for p in EMAIL_ONLY)


def parse_urgency(norm: str) -> str | None:
    if norm in {"1", "2", "3"}:
        return {"1": "high", "2": "medium", "3": "low"}[norm]
    if re.search(r"\b(today|asap|urgent|now|emergency|hoy|urgente|ahora|ya)\b", norm):
        return "high"
    if re.search(r"\b(week|semana|soon|pronto)\b", norm):
        return "medium"
    if re.search(r"\b(flexible|anytime|whenever|no rush|cualquier|sin apuro|later|despues)\b", norm):
        return "low"
    return None


def pick_option(options_by_locale: dict[str, list[str]], text: str, locale: str) -> int | None:
    """Devuelve el indice de la opcion elegida (numero o texto, en cualquiera de los dos idiomas)."""
    t = normalize(text)
    if not t:
        return None
    n = len(options_by_locale.get("en", []))
    if t.isdigit():
        i = int(t)
        return i - 1 if 1 <= i <= n else None
    langs = [locale] + [l for l in options_by_locale if l != locale]
    for exact in (True, False):
        for lang in langs:
            for i, opt in enumerate(options_by_locale.get(lang, [])):
                key = normalize(opt.split("(")[0])
                if (exact and key == t) or (not exact and len(t) >= 3 and (key.startswith(t) or t in key or key in t)):
                    return i
    return None

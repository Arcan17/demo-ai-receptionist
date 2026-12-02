"""Parseo del Markdown bilingue del negocio."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from pathlib import Path

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


@dataclass
class Faq:
    question_en: str
    answer_en: str
    question_es: str | None = None
    answer_es: str | None = None

    def question(self, loc: str) -> str:
        return self.question_es if loc == "es" and self.question_es else self.question_en

    def answer(self, loc: str) -> str | None:
        return self.answer_es if loc == "es" else self.answer_en


@dataclass
class BookingConfig:
    enabled: bool = False
    slot_minutes: int = 30
    type_label: dict = field(default_factory=lambda: {"en": "type", "es": "tipo"})
    type_options: dict = field(default_factory=lambda: {"en": [], "es": []})
    keywords: dict = field(default_factory=lambda: {"en": [], "es": []})


@dataclass
class Business:
    name: str
    notice: dict
    city: str = ""
    address: str = ""
    phone: str = ""
    email: str = ""
    timezone: str = "America/Chicago"
    short_notice: dict = field(default_factory=dict)
    disclaimer: dict = field(default_factory=dict)
    booking: BookingConfig = field(default_factory=BookingConfig)
    hours: dict = field(default_factory=dict)  # weekday(0=mon) -> (time, time)
    faqs: list = field(default_factory=list)
    profile: str = ""            # "professional" (bufete, contador) o "service" (oficios, home services)
    prefix: str = ""             # prefijo de los ids de lead (HP-xxxx)
    advice_phrases: list = field(default_factory=list)   # frases que el bot NO responde (consejo legal, diagnostico)
    out_of_scope: list = field(default_factory=list)     # temas fuera del alcance del negocio
    out_of_scope_msg: dict = field(default_factory=dict)
    landing: dict = field(default_factory=dict)          # {"en": {headline, sub, bullets}, "es": {...}}


def _split(v: str, sep: str = "|") -> list[str]:
    return [p.strip() for p in v.split(sep) if p.strip()]


def _parse_hours(raw: dict[str, str]) -> dict:
    out = {}
    for key, val in raw.items():
        a, _, b = key.partition("-")
        days = DAYS[DAYS.index(a):DAYS.index(b) + 1] if b else [a]
        o, _, c = val.partition("-")
        oh, om = o.split(":")
        ch, cm = c.split(":")
        for d in days:
            out[DAYS.index(d)] = (time(int(oh), int(om)), time(int(ch), int(cm)))
    return out


def parse_business(text: str) -> Business:
    name = ""
    notices: list[str] = []
    meta: dict[str, str] = {}
    book: dict[str, str] = {}
    hours: dict[str, str] = {}
    faqs: list[Faq] = []
    section = "head"
    cur: dict | None = None

    def flush() -> None:
        nonlocal cur
        if cur and cur["lines"][0] and "\n".join(cur["lines"][0]).strip():
            ans = [" ".join(l for l in lines if l).strip() for lines in cur["lines"]]
            faqs.append(Faq(cur["q"], ans[0], cur["qes"], ans[1] if len(ans) > 1 and ans[1] else None))
        cur = None

    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("# ") and not name:
            name = s[2:].strip()
        elif s.startswith("## "):
            flush()
            t = s[3:].strip().lower()
            section = ("booking" if t in {"booking", "calendario"} else "hours" if t == "hours"
                       else "faq" if t == "faqs" else "other")
        elif section == "head":
            if s.startswith(">"):
                notices.append(s.lstrip("> ").strip())
            elif ":" in s:
                k, _, v = s.partition(":")
                meta[k.strip().lower()] = v.strip()
        elif section in {"booking", "hours"} and s.startswith("- ") and ":" in s:
            k, _, v = s[2:].partition(":")
            (book if section == "booking" else hours)[k.strip().lower()] = v.strip()
        elif section == "faq":
            if s.startswith("### "):
                flush()
                cur = {"q": s[4:].strip(), "qes": None, "lines": [[]], "markers": 0}
            elif cur is not None and s.startswith("#### es:"):
                cur["markers"] += 1
                body = s[len("#### es:"):].strip()
                if cur["markers"] == 1:
                    cur["qes"] = body or None
                else:
                    cur["lines"].append([body] if body else [])
            elif cur is not None and s:
                cur["lines"][-1].append(s)
    flush()
    if not name:
        raise ValueError("El Markdown debe empezar con '# Nombre'")
    bc = BookingConfig(
        enabled=book.get("enabled", "no").lower() in {"yes", "si", "true", "1"},
        slot_minutes=int(book.get("slot_minutes", "30") or 30),
        type_label={"en": book.get("type_label_en", "type"), "es": book.get("type_label_es", "tipo")},
        type_options={"en": _split(book.get("type_options_en", "")), "es": _split(book.get("type_options_es", ""))},
        keywords={"en": [k.lower() for k in _split(book.get("keywords_en", ""), ",")],
                  "es": [k.lower() for k in _split(book.get("keywords_es", ""), ",")]},
    )
    landing = {}
    for loc in ("en", "es"):
        if meta.get(f"headline_{loc}"):
            landing[loc] = {"headline": meta[f"headline_{loc}"], "sub": meta.get(f"sub_{loc}", ""),
                            "bullets": _split(meta.get(f"bullets_{loc}", ""))}
    return Business(
        profile=meta.get("profile", "").lower(), prefix=meta.get("prefix", "").upper(),
        advice_phrases=[p.lower() for p in _split(meta.get("advice_phrases", ""))],
        out_of_scope=[p.lower() for p in _split(meta.get("out_of_scope", ""))], landing=landing,
        out_of_scope_msg={"en": meta.get("out_of_scope_en", ""), "es": meta.get("out_of_scope_es", "")},
        name=name, notice={"en": notices[0] if notices else "", "es": notices[1] if len(notices) > 1 else (notices[0] if notices else "")},
        city=meta.get("city", ""), address=meta.get("address", ""), phone=meta.get("phone", ""), email=meta.get("email", ""),
        timezone=meta.get("timezone", "America/Chicago"),
        short_notice={"en": meta.get("short_notice_en", ""), "es": meta.get("short_notice_es", "")},
        disclaimer={"en": meta.get("disclaimer_en", ""), "es": meta.get("disclaimer_es", "")},
        booking=bc, hours=_parse_hours(hours), faqs=faqs)


def load_business(path: Path | str) -> Business:
    return parse_business(Path(path).read_text(encoding="utf-8"))

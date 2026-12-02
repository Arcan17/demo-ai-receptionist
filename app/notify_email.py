"""Resumen por correo (SMTP si esta configurado) y artefacto en data/exports/summaries/."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .calendar_stub import slot_label
from .i18n import t
from .models import Booking, Lead, Message, OutboundEmail

log = logging.getLogger(__name__)


def smtp_configured() -> bool:
    return bool(config.env("SMTP_HOST"))


def _block(loc: str, lead: Lead, booking: Booking | None, tz: str, transcript: list[Message], subject: str) -> str:
    urg = t({"high": "urg_high", "medium": "urg_medium", "low": "urg_low"}.get(lead.urgency, "urg_low"), loc)
    slot = slot_label(booking.start_at, tz, loc) + " CT" if booking else t("sum_none", loc)
    lines = [f"## {subject}", "",
             f"- {t('sum_title', loc)}: {lead.public_id}",
             f"- Name: {lead.name}" if loc == "en" else f"- Nombre: {lead.name}",
             f"- Email: {lead.email}" if loc == "en" else f"- Correo: {lead.email}",
             f"- Phone: {lead.phone or t('phone_none', loc)}" if loc == "en" else f"- Teléfono: {lead.phone or t('phone_none', loc)}",
             f"- Need: {lead.need_type}" if loc == "en" else f"- Necesidad: {lead.need_type}",
             f"- Details: {lead.need_detail}" if loc == "en" else f"- Detalle: {lead.need_detail}",
             f"- Timing: {urg}" if loc == "en" else f"- Plazo: {urg}",
             f"- {t('sum_slot', loc)}: {slot}" + (f" ({booking.public_id})" if booking else ""),
             f"- {t('sum_language', loc)}: {lead.locale.upper()}", "", f"### {t('sum_transcript', loc)}"]
    for m in transcript[-10:]:
        who = ("Visitor" if loc == "en" else "Visitante") if m.role == "user" else "Bot"
        lines.append(f"- **{who}:** {m.content[:200].replace(chr(10), ' ')}")
    return "\n".join(lines)


def build_summary(db: Session, lead: Lead, booking: Booking | None, tz: str, dataset: str) -> tuple[str, str]:
    key = "email_subject_law" if dataset in {"law", "professional"} else "email_subject_home"
    subj_en = t(key, "en")
    msgs = db.scalars(select(Message).where(Message.session_key == lead.session_key).order_by(Message.id)).all()
    body = "FICTIONAL DEMO DATA — not a real lead.\n\n" + _block("en", lead, booking, tz, msgs, subj_en)
    if lead.locale == "es":
        body += "\n\n---\n\n" + _block("es", lead, booking, tz, msgs, t(key, "es"))
    return subj_en, body


def deliver(db: Session, lead: Lead, booking: Booking | None, tz: str, dataset: str) -> OutboundEmail:
    subject, body = build_summary(db, lead, booking, tz, dataset)
    folder = config.exports_dir() / "summaries"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{lead.public_id}.md"
    path.write_text(f"# {subject}\n\n{body}\n", encoding="utf-8")
    to = config.env("BUSINESS_INBOX", "owner@example.invalid")
    sent = False
    if smtp_configured():
        try:
            msg = EmailMessage()
            msg["Subject"], msg["From"], msg["To"] = subject, config.env("SMTP_FROM", "receptionist@example.invalid"), to
            msg.set_content(body)
            with smtplib.SMTP(config.env("SMTP_HOST"), config.int_env("SMTP_PORT", 587), timeout=15) as s:
                s.starttls()
                if config.env("SMTP_USER"):
                    s.login(config.env("SMTP_USER"), config.env("SMTP_PASSWORD"))
                s.send_message(msg)
            sent = True
        except Exception:  # noqa: BLE001
            log.warning("SMTP fallo; queda el artefacto", exc_info=True)
    else:
        log.info("SMTP no configurado; resumen guardado en %s", path)
    row = OutboundEmail(to=to, subject=subject, body=body, sent=sent, path=str(path))
    db.add(row)
    db.flush()
    return row

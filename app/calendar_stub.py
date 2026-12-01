"""Calendario de mentira: slots generados desde '## Hours'; reservas en la base, sin doble reserva."""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Booking

LUNCH = (time(12, 0), time(13, 0))
WEEKDAYS = {"en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "es": ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]}
MONTHS = {"en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
          "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]}


class SlotTaken(Exception):
    """El horario ya esta reservado o ya no existe."""


@dataclass
class Cal:
    dataset: str
    hours: dict  # weekday -> (open, close)
    tz: str = "America/Chicago"
    slot_minutes: int = 30


def aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def naive(dt: datetime) -> datetime:
    return aware(dt).replace(tzinfo=None)


def slot_label(start: datetime, tz: str, locale: str = "en") -> str:
    """Etiqueta sin zona horaria (la zona va en el texto de introduccion)."""
    d = aware(start).astimezone(ZoneInfo(tz))
    if locale == "es":
        return f"{WEEKDAYS['es'][d.weekday()]} {d.day} {MONTHS['es'][d.month - 1]}, {d:%H:%M}"
    h12 = d.hour % 12 or 12
    return f"{WEEKDAYS['en'][d.weekday()]}, {MONTHS['en'][d.month - 1]} {d.day} at {h12}:{d:%M} {'AM' if d.hour < 12 else 'PM'}"


def generate_slots(cal: Cal, now: datetime, days: int = 10, start_date: date | None = None,
                   lead_minutes: int = 60) -> list[datetime]:
    """Slots (UTC aware) de los proximos `days` dias con horario, excluyendo almuerzo y el pasado cercano."""
    z = ZoneInfo(cal.tz)
    earliest = aware(now) + timedelta(minutes=lead_minutes)
    day = start_date or aware(now).astimezone(z).date()
    out: list[datetime] = []
    counted, guard = 0, 0
    step = timedelta(minutes=cal.slot_minutes)
    while counted < days and guard < 60:
        guard += 1
        hrs = cal.hours.get(day.weekday())
        if hrs:
            counted += 1
            cur = datetime.combine(day, hrs[0], tzinfo=z)
            close = datetime.combine(day, hrs[1], tzinfo=z)
            lunch_s, lunch_e = (datetime.combine(day, t, tzinfo=z) for t in LUNCH)
            while cur + step <= close:
                if not (cur < lunch_e and cur + step > lunch_s) and cur.astimezone(timezone.utc) >= earliest:
                    out.append(cur.astimezone(timezone.utc))
                cur += step
        day += timedelta(days=1)
    return out


def _held(db: Session, dataset: str) -> set[datetime]:
    rows = db.scalars(select(Booking.start_at).where(Booking.dataset == dataset, Booking.status == "held")).all()
    return set(rows)


def list_slots(db: Session, cal: Cal, now: datetime | None = None, days: int = 10, start_date: date | None = None,
               limit: int | None = None) -> list[datetime]:
    now = now or datetime.now(timezone.utc)
    held = _held(db, cal.dataset)
    free = [s for s in generate_slots(cal, now, days, start_date) if naive(s) not in held]
    return free[:limit] if limit else free


def hold(db: Session, cal: Cal, start: datetime, lead_id: int, now: datetime | None = None) -> Booking:
    """Reserva atomica: si el slot esta tomado o no existe, levanta SlotTaken."""
    now = now or datetime.now(timezone.utc)
    valid = {naive(s) for s in generate_slots(cal, now, days=15)}
    if naive(start) not in valid:
        raise SlotTaken("invalid")
    st = naive(start)
    b = Booking(public_id="BK-" + secrets.token_hex(2).upper(), lead_id=lead_id, dataset=cal.dataset, start_at=st,
                end_at=st + timedelta(minutes=cal.slot_minutes), status="held",
                slot_key=f"{cal.dataset}|{st.isoformat()}")
    try:
        with db.begin_nested():
            db.add(b)
            db.flush()
    except IntegrityError:
        raise SlotTaken("taken")
    return b

"""Leads y reservas de ejemplo (2 slots ya 'held') para que el inbox no nazca vacio."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .calendar_stub import Cal, hold, list_slots
from .models import Lead

EXAMPLES = [("Alex Kim", "alex.kim@example.invalid", "(512) 555-0111", "en"),
            ("Sofía Delgado", "sofia.delgado@example.invalid", "(512) 555-0122", "es")]


def seed_if_empty(db: Session, cal: Cal, prefix: str, needs: list[str], now: datetime | None = None) -> int:
    if db.scalar(select(func.count(Lead.id))):
        return 0
    now = now or datetime.now(timezone.utc)
    free = list_slots(db, cal, now)
    n = 0
    for i, (name, email, phone, loc) in enumerate(EXAMPLES):
        if len(free) <= 2 + i * 3:
            break
        lead = Lead(public_id=f"{prefix}-{secrets.token_hex(2).upper()}", session_key=f"seed-{i}", locale=loc, dataset=cal.dataset,
                    name=name, email=email, phone=phone, need_type=needs[i % len(needs)],
                    need_detail="Example lead created by the seed script.", urgency="medium", status="booked")
        db.add(lead)
        db.flush()
        hold(db, cal, free[2 + i * 3], lead.id, now)
        n += 1
    return n

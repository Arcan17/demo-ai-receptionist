from datetime import datetime, timezone

import pytest
from zoneinfo import ZoneInfo

from app import config
from app.calendar_stub import Cal, SlotTaken, generate_slots, hold, list_slots, slot_label
from app.data_loader import load_business
from app.db import session_scope
from app.models import Lead

HOURS = load_business(config.BASE_DIR / "data" / "law_firm.md").hours
CAL = Cal("law", HOURS)
CT = ZoneInfo("America/Chicago")
MON_8AM = datetime(2026, 12, 7, 8, 0, tzinfo=CT).astimezone(timezone.utc)


def _lead(s, n="x"):
    l = Lead(public_id=f"HP-{n}", session_key=n, dataset="law", name="N", email="e@x.co")
    s.add(l); s.flush()
    return l


def test_generation_skips_lunch_weekends_and_past():
    slots = generate_slots(CAL, MON_8AM, days=10)
    local = [s.astimezone(CT) for s in slots]
    assert local[0].hour == 9 and local[0].minute == 0
    assert all(not (12 <= d.hour < 13) for d in local)
    assert all(d.weekday() < 5 for d in local)
    assert len({d.date() for d in local}) == 10
    assert max(d.hour * 60 + d.minute for d in local) == 16 * 60 + 30


def test_weekend_start_rolls_to_monday():
    sat = datetime(2026, 12, 5, 10, 0, tzinfo=CT)
    first = generate_slots(CAL, sat, days=2)[0].astimezone(CT)
    assert first.weekday() == 0 and first.hour == 9


def test_list_excludes_held_and_second_hold_fails():
    with session_scope() as s:
        lead = _lead(s)
        first = list_slots(s, CAL, MON_8AM)[0]
        hold(s, CAL, first, lead.id, MON_8AM)
        assert first not in list_slots(s, CAL, MON_8AM)
        with pytest.raises(SlotTaken):
            hold(s, CAL, first, lead.id, MON_8AM)
        with pytest.raises(SlotTaken):
            hold(s, CAL, datetime(2026, 12, 7, 18, 0, tzinfo=timezone.utc), lead.id, MON_8AM)  # 12:00 CT almuerzo


def test_labels_in_central_time():
    s = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)  # 9:00 CT
    assert slot_label(s, "America/Chicago", "en") == "Tue, Dec 8 at 9:00 AM"
    assert slot_label(s, "America/Chicago", "es") == "mar 8 dic, 09:00"

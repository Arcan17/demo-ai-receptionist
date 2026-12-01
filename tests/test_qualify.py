from app import qualify
from app.textutil import normalize

from .conftest import LAW_EN, LAW_ES, chat, flow


def test_parsers():
    assert qualify.parse_email("it's Jane@Example.com ok") == "jane@example.com"
    assert qualify.parse_email("no email") is None
    assert qualify.parse_urgency("today") == "high" and qualify.parse_urgency("esta semana") == "medium"
    assert qualify.parse_urgency("flexible") == "low" and qualify.parse_urgency("hmm") is None
    assert qualify.is_yes(normalize("Sí")) and qualify.is_no("no") and qualify.is_cancel(normalize("cancelar"))


def test_full_flow_en(client):
    j, _ = flow(client, LAW_EN)
    assert j["state"] == "offer_slots" and len(j["slots"]) == 3 and "demo slots" in j["reply"]
    assert j["lead_id"].startswith("HP-")


def test_full_flow_es_books(client):
    j, sid = flow(client, LAW_ES, locale="es")
    assert j["state"] == "offer_slots" and "Cuál" not in j["reply"] and "hora del Centro" in j["reply"]
    j = chat(client, "2", sid)
    assert j["booking_id"].startswith("BK-") and "Listo." in j["reply"] and j["state"] == "done"


def test_invalid_email_reasked(client):
    j, _ = flow(client, ["book a consult", "Jane", "not-an-email"])
    assert j["state"] == "ask_email" and "valid email" in j["reply"]


def test_cancel_midflow(client):
    j, sid = flow(client, ["book a consult", "Jane", "jane@example.com", "cancel"])
    assert j["state"] == "idle" and "cancelled" in j["reply"]


def test_confirm_no_restarts(client):
    j, _ = flow(client, LAW_EN[:-1] + ["no"])
    assert j["state"] == "ask_name"


def test_message_only_option(client):
    steps = ["book a consult", "Jane", "jane@example.com", "skip", "4", "Just a question for the team", "flexible", "yes"]
    j, _ = flow(client, steps)
    assert j["state"] == "done" and j["slots"] is None and "left your message" in j["reply"]


def test_email_only_instead_of_slot(client):
    j, sid = flow(client, LAW_EN)
    j = chat(client, "just have someone email me", sid)
    assert j["state"] == "done" and "email" in j["reply"].lower() and j["booking_id"] is None

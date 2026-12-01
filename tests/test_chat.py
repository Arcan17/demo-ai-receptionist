from .conftest import LAW_EN, chat, flow


def test_health_info(client):
    h = client.get("/health").json()
    assert h["ok"] and h["business"] == "Harbor & Pike PLLC" and h["faq_count"] >= 6 and not h["llm_enabled"]
    i = client.get("/api/info").json()
    assert i["strings"]["en"]["send"] == "Send" and i["strings"]["es"]["send"] == "Enviar"
    assert "FICTIONAL" in i["fiction_notice"]


def test_default_english_greeting(client):
    j = chat(client, "Hi")
    assert j["locale"] == "en" and "virtual front desk" in j["reply"] and "not a lawyer" in j["reply"]


def test_faq_answers_from_file(client):
    assert "$150" in chat(client, "How much is a consult?")["reply"]
    r = chat(client, "What areas do you handle?")["reply"]
    assert "formation" in r and "Demo only" in r


def test_spanish_faq_and_fallback(client):
    j = chat(client, "¿Cuál es el horario?", locale="es")
    assert "lunes a viernes" in j["reply"] and j["locale"] == "es"


def test_no_legal_advice(client):
    for q in ("Can you represent me in a criminal case?", "tell me if I should sue my landlord"):
        j = chat(client, q)
        assert j["state"] == "idle" and "legal advice" in j["reply"] and "lawyer" not in j["reply"].replace("not a lawyer", "")
    assert "outside" in chat(client, "Can you represent me in a criminal case?")["reply"]


def test_validation(client):
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/chat", json={"message": "x" * 2001}).status_code == 422


def test_locale_switch_midflow_keeps_state(client):
    j, sid = flow(client, ["book a consult", "Jane"])
    assert j["state"] == "ask_email"
    r = client.post("/api/locale", json={"session_id": sid, "locale": "es"}).json()
    assert r["locale"] == "es" and "español" in r["reply"] and r["state"] == "ask_email"
    j = chat(client, "malo", sid)
    assert j["state"] == "ask_email" and "correo" in j["reply"]
    assert client.post("/api/locale", json={"session_id": sid, "locale": "fr"}).status_code == 422


def test_double_booking_gets_friendly_error_and_new_list(client):
    a, sa = flow(client, LAW_EN)
    b, sb = flow(client, LAW_EN)
    assert a["slots"][0]["start"] == b["slots"][0]["start"]
    assert chat(client, "1", sa)["booking_id"]
    j = chat(client, "1", sb)
    assert j["booking_id"] is None and "just taken" in j["reply"] and j["state"] == "offer_slots"
    assert j["slots"] and a["slots"][0]["start"] not in [s["start"] for s in j["slots"]]


def test_api_slots_and_bookings(client):
    s = client.get("/api/slots").json()["slots"]
    assert 5 <= len(s) <= 8
    assert client.get("/api/slots", params={"from": "bad"}).status_code == 422
    assert client.post("/api/bookings", json={"session_id": "nope", "slot_start": s[0]["start"]}).status_code == 409
    j, sid = flow(client, LAW_EN)
    r = client.post("/api/bookings", json={"session_id": sid, "slot_start": j["slots"][1]["start"]})
    assert r.status_code == 200 and r.json()["booking_id"].startswith("BK-")


def test_homeservices_flow(make_client):
    c = make_client("homeservices")
    j, sid = flow(c, ["My sink is leaking", "Sam Lee", "sam@example.com", "skip", "Plumbing", "Kitchen sink leak", "today", "yes"])
    assert j["lead_id"].startswith("BP-") and j["state"] == "offer_slots"
    j = chat(c, "1", sid)
    assert j["booking_id"]
    assert "remotely" in chat(c, "why is my AC not cooling?")["reply"]
    assert "$95" in chat(c, "what is the emergency fee?")["reply"]

from app import db, notify_email
from app.models import Lead, OutboundEmail

from .conftest import LAW_EN, LAW_ES, chat, flow


def _summary(tmp_path, lead_id):
    return (tmp_path / "exports" / "summaries" / f"{lead_id}.md").read_text(encoding="utf-8")


def test_artifact_after_booking_without_smtp(client, tmp_path):
    j, sid = flow(client, LAW_EN)
    j = chat(client, "1", sid)
    txt = _summary(tmp_path, j["lead_id"])
    for needle in ("Jane Doe", "jane.doe@example.com", "Business formation", "Form an LLC for my bakery", j["booking_id"], "Short transcript", "EN"):
        assert needle in txt
    with db.session_scope() as s:
        assert s.query(OutboundEmail).one().sent is False


def test_spanish_block(client, tmp_path):
    j, sid = flow(client, LAW_ES, locale="es")
    j = chat(client, "1", sid)
    txt = _summary(tmp_path, j["lead_id"])
    assert "Ana Torres" in txt and "Nueva solicitud de consulta" in txt and "Transcripción breve" in txt


def test_resend_requires_password_and_regenerates(client, tmp_path):
    j, sid = flow(client, LAW_EN)
    j = chat(client, "1", sid)
    lid = j["lead_id"]
    assert client.post(f"/api/jobs/resend-summary/{lid}").status_code == 401
    (tmp_path / "exports" / "summaries" / f"{lid}.md").unlink()
    r = client.post(f"/api/jobs/resend-summary/{lid}", headers={"X-Inbox-Password": "demo-inbox"})
    assert r.status_code == 200 and r.json()["sent"] is False
    assert "Jane Doe" in _summary(tmp_path, lid)
    assert client.post("/api/jobs/resend-summary/NOPE", headers={"X-Inbox-Password": "demo-inbox"}).status_code == 404


def test_smtp_failure_does_not_raise(client, tmp_path, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SMTP_PORT", "1")
    j, sid = flow(client, LAW_EN)
    assert chat(client, "1", sid)["booking_id"]


def test_inbox(client):
    assert client.get("/inbox").status_code == 401
    j, sid = flow(client, LAW_EN)
    chat(client, "1", sid)
    chat(client, "talk to a person", sid)
    assert client.post("/inbox/login", data={"password": "bad"}).status_code == 401
    assert client.post("/inbox/login", data={"password": "demo-inbox"}, follow_redirects=False).status_code == 303
    page = client.get("/inbox").text
    assert "Jane Doe" in page and "FICTIONAL DEMO DATA" in page and "BK-" in page and "Asked for a person" in page


def test_inbox_locked_without_password(client, monkeypatch):
    monkeypatch.setenv("INBOX_PASSWORD", "")
    r = client.get("/inbox", headers={"X-Inbox-Password": ""})
    assert r.status_code == 401 and "locked" in r.text


def test_seed_two_held(make_client, monkeypatch):
    monkeypatch.setenv("SEED_ON_EMPTY", "1")
    c = make_client("law")
    page = c.get("/inbox", headers={"X-Inbox-Password": "demo-inbox"}).text
    assert "Alex Kim" in page and "Sofía Delgado" in page

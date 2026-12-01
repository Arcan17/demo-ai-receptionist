import hashlib

from fastapi.testclient import TestClient

from .conftest import chat


def test_login_lockout(client):
    for _ in range(5):
        assert client.post("/inbox/login", data={"password": "bad"}).status_code == 401
    r = client.post("/inbox/login", data={"password": "demo-inbox"})
    assert r.status_code == 429 and "Too many attempts" in r.text
    assert client.post("/api/jobs/resend-summary/X", headers={"X-Inbox-Password": "demo-inbox"}).status_code == 429


def test_cookie_is_random_session(client):
    r = client.post("/inbox/login", data={"password": "demo-inbox"}, follow_redirects=False)
    tok = r.cookies.get("inbox_auth")
    assert tok and len(tok) >= 32 and tok != hashlib.sha256(b"inbox:demo-inbox").hexdigest()
    assert client.get("/inbox").status_code == 200
    from app.main import create_app
    with TestClient(create_app(), cookies={"inbox_auth": hashlib.sha256(b"inbox:demo-inbox").hexdigest()}) as c2:
        assert c2.get("/inbox").status_code == 401


def test_cookie_flags_under_https_proxy(client):
    r = client.post("/inbox/login", data={"password": "demo-inbox"}, headers={"X-Forwarded-Proto": "https"}, follow_redirects=False)
    sc = r.headers["set-cookie"].lower()
    assert "secure" in sc and "httponly" in sc and "samesite=strict" in sc


def test_api_rate_limit_covers_chat_locale_and_bookings(make_client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    c = make_client("law")
    assert c.post("/api/chat", json={"message": "hi"}).status_code == 200
    assert c.post("/api/locale", json={"session_id": "s1", "locale": "es"}).status_code == 200
    assert c.post("/api/chat", json={"message": "hi"}).status_code == 200
    assert c.post("/api/locale", json={"session_id": "s2", "locale": "es"}).status_code == 429
    assert c.post("/api/bookings", json={"session_id": "s", "slot_start": "2030-01-01T10:00:00+00:00"}).status_code == 429

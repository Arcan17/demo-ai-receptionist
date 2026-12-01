import os

import pytest

for k in ("OPENAI_API_KEY", "DATABASE_URL", "SMTP_HOST", "FAQ_PATH"):
    os.environ.pop(k, None)

from app import db  # noqa: E402


@pytest.fixture(autouse=True)
def _env(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("DEMO_DATASET", "law")
    monkeypatch.setenv("INBOX_PASSWORD", "demo-inbox")
    monkeypatch.setenv("SEED_ON_EMPTY", "0")
    for k in ("OPENAI_API_KEY", "SMTP_HOST", "FAQ_PATH", "DEFAULT_LOCALE"):
        monkeypatch.delenv(k, raising=False)
    db.reset_engine()
    db.init_db()
    yield
    db.reset_engine("sqlite:///:memory:")


@pytest.fixture
def make_client(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    opened = []

    def _make(dataset="law"):
        monkeypatch.setenv("DEMO_DATASET", dataset)
        c = TestClient(create_app())
        c.__enter__()
        opened.append(c)
        return c

    yield _make
    for c in opened:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    return make_client("law")


def chat(c, msg, sid=None, locale=None):
    body = {"message": msg, "session_id": sid}
    if locale:
        body["locale"] = locale
    r = c.post("/api/chat", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def flow(c, steps, sid=None, locale=None):
    j = None
    for s in steps:
        j = chat(c, s, sid, locale)
        sid = j["session_id"]
        locale = None
    return j, sid


LAW_EN = ["I need help forming an LLC", "Jane Doe", "jane.doe@example.com", "skip", "1",
          "Form an LLC for my bakery", "this week", "yes"]
LAW_ES = ["Quiero constituir una sociedad", "Ana Torres", "ana.torres@example.com", "omitir", "1",
          "Constituir una sociedad para mi panadería", "esta semana", "sí"]

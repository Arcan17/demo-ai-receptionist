"""Cliente nuevo = archivo de contenido nuevo, sin tocar app/."""
import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import shutil
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "data" / "_template_client.md"
    shutil.copy(src, tmp_path / "acme.md")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DEMO_DATASET", "acme")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 't.db'}")
    from app import main
    importlib.reload(main)
    with TestClient(main.create_app()) as c:
        yield c


def chat(c, text, sid="s1"):
    return c.post("/api/chat", json={"session_id": sid, "message": text, "locale": "en"}).json()["reply"]


def test_new_client_loads_from_content_only(client):
    assert client.get("/health").json()["business"] == "Business Name Here"
    assert "Your headline here." in client.get("/").text


def test_new_client_faq_advice_and_scope(client):
    assert "9:00" in chat(client, "What are your hours?")
    assert "outside what we handle" in chat(client, "I need audit defense", "s2")
    assert "collect" in chat(client, "can i deduct my car?", "s3").lower() or "cannot" in chat(client, "can i deduct my car?", "s4").lower()

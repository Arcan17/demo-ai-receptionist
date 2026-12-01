import pytest

from app import config
from app.data_loader import load_business, parse_business


@pytest.mark.parametrize("f,name", [("law_firm.md", "Harbor & Pike PLLC"), ("home_services.md", "BrightPath Home Services")])
def test_load(f, name):
    b = load_business(config.BASE_DIR / "data" / f)
    assert b.name == name and len(b.faqs) >= 6
    assert sum(1 for x in b.faqs if x.answer_es and x.question_es) >= 6
    assert b.booking.enabled and b.timezone == "America/Chicago" and b.hours
    assert "FICTIONAL" in b.notice["en"] and "FICTICIOS" in b.notice["es"]
    assert len(b.booking.type_options["en"]) == len(b.booking.type_options["es"]) >= 4


def test_missing_translation_is_none():
    b = parse_business("# X\n\n## FAQs\n\n### Q?\nAnswer.\n")
    assert b.faqs[0].answer_es is None and b.faqs[0].answer("es") is None


def test_aliases(monkeypatch):
    for a, d in [("legal", "law"), ("harbor", "law"), ("hvac", "homeservices"), ("brightpath", "homeservices"), ("zzz", "law")]:
        monkeypatch.setenv("DEMO_DATASET", a)
        assert config.dataset_name() == d


def test_switch(make_client):
    h = make_client("homeservices").get("/health").json()
    assert h["business"] == "BrightPath Home Services" and h["dataset"] == "homeservices"

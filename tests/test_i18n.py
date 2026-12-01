from app.i18n import STRINGS, norm_locale, t, ui_strings


def test_basic():
    assert t("send", "en") == "Send" and t("send", "es") == "Enviar"
    assert t("send", "fr") == "Send" and t("send", None) == "Send"
    assert norm_locale("xx") == "en"


def test_every_key_has_both_languages():
    for k, v in STRINGS.items():
        assert "en" in v and "es" in v, k
        if k != "faq_no_es":
            assert v["en"] and v["es"], k


def test_spec_strings():
    assert t("widget_title", "en") == "Front desk" and t("widget_title", "es") == "Recepción"
    assert t("placeholder", "es") == "Escribe un mensaje…"
    assert t("book_cta", "es") == "Reservar una consulta"
    assert t("booked", "en", slot="X", id="BK-1") == "You’re all set. We held X CT. A teammate would confirm this in a real firm. Your reference is BK-1."
    assert "hora del Centro" in t("booked", "es", slot="X", id="BK-1")
    assert t("email_subject_law", "en") == "New consult request — Harbor & Pike PLLC (demo)"
    assert t("banner", "en").startswith("FICTIONAL DEMO DATA")
    assert ui_strings("es")["send"] == "Enviar"

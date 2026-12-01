def test_landing_has_banner_widget_and_english_default(client):
    html = client.get("/").text
    assert "FICTIONAL DEMO DATA" in html and "/static/widget.js" in html and "Harbor &amp; Pike PLLC" in html
    assert "Language" in html


def test_landing_spanish(client):
    html = client.get("/?lang=es").text
    assert "DATOS FICTICIOS" in html and "Idioma" in html


def test_widget_page_and_toggle(client):
    html = client.get("/widget").text
    assert ">Send<" in html and 'data-l="es"' in html and 'data-l="en"' in html and "FICTIONAL DEMO DATA" in html
    es = client.get("/widget?lang=es").text
    assert ">Enviar<" in es and "DATOS FICTICIOS" in es


def test_loader_script(client):
    js = client.get("/static/widget.js")
    assert js.status_code == 200 and "iframe" in js.text and "/widget" in js.text


def test_homeservices_landing(make_client):
    html = make_client("homeservices").get("/").text
    assert "BrightPath" in html and "$89 diagnostic" in html

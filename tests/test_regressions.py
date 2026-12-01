from .conftest import chat


def test_diagnostic_fee_faq_not_blocked_as_advice(make_client):
    c = make_client("homeservices")
    assert "$89" in chat(c, "How much is a diagnostic visit?")["reply"]
    assert "$89" in chat(c, "What is the diagnostic fee?")["reply"]
    assert "diagnose a system remotely" in chat(c, "Can you diagnose my furnace over chat?")["reply"]


def test_visa_card_and_court_house_are_not_out_of_scope(client):
    assert "outside" not in chat(client, "Do you accept Visa cards?")["reply"]
    assert "outside" not in chat(client, "Where is the court house near your office?")["reply"]
    assert "outside" in chat(client, "I need help with my visa application")["reply"]
    assert "outside" in chat(client, "I was in a car accident")["reply"]

from app import config
from app.data_loader import load_business
from app.rag import Retriever

R = Retriever(load_business(config.BASE_DIR / "data" / "law_firm.md").faqs)


def test_en_questions():
    assert "practice areas" in R.best("What areas do you handle?").faq.question_en.lower()
    assert "consult" in R.best("How much is a consult?").faq.question_en.lower()


def test_es_hours_question():
    assert "hours" in R.best("¿Cuál es el horario?").faq.question_en.lower()


def test_absurd_below_threshold():
    assert R.best("do you sell bitcoin tokens") is None

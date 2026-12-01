"""Retriever TF-IDF bilingue sobre las FAQ + redaccion opcional con LLM."""
from __future__ import annotations

import logging
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import config
from .data_loader import Faq
from .textutil import stem_text

log = logging.getLogger(__name__)
STOPWORDS = ["de", "la", "el", "los", "las", "un", "una", "y", "o", "a", "en", "con", "por", "para", "que", "es", "son",
             "se", "su", "al", "del", "lo", "me", "mi", "tu", "te", "si", "no", "como", "cual", "cuales", "hay", "ustedes",
             "the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "do", "does", "you", "your", "we", "our", "i",
             "can", "me", "my", "it", "for", "what", "how", "on", "at", "with", "this", "that", "be"]


@dataclass
class Match:
    faq: Faq
    score: float


class Retriever:
    def __init__(self, faqs: list[Faq], threshold: float = 0.12):
        self.faqs, self.threshold = faqs, threshold
        qd = [stem_text(f"{f.question_en} {f.question_es or ''}") for f in faqs]
        ad = [stem_text(f"{f.question_en} {f.question_es or ''} {f.answer_en} {f.answer_es or ''}") for f in faqs]
        self.vec = TfidfVectorizer(preprocessor=lambda s: s, stop_words=STOPWORDS, ngram_range=(1, 2), sublinear_tf=True)
        self.full = self.vec.fit_transform(ad) if faqs else None
        self.questions = self.vec.transform(qd) if faqs else None

    def search(self, query: str, k: int = 3) -> list[Match]:
        if self.full is None:
            return []
        q = self.vec.transform([stem_text(query)])
        if q.nnz == 0:
            return []
        sc = 0.65 * cosine_similarity(q, self.questions)[0] + 0.35 * cosine_similarity(q, self.full)[0]
        return [Match(self.faqs[i], float(sc[i])) for i in sc.argsort()[::-1][:k] if sc[i] > 0]

    def best(self, query: str) -> Match | None:
        r = self.search(query, 1)
        return r[0] if r and r[0].score >= self.threshold else None


def generate_with_llm(question: str, matches: list[Match], business: str, locale: str) -> str | None:
    key = config.env("OPENAI_API_KEY")
    if not key or not matches:
        return None
    try:
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_openai import ChatOpenAI

        ctx = "\n\n".join(f"Q: {m.faq.question_en}\nA: {m.faq.answer(locale) or m.faq.answer_en}" for m in matches)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are the virtual front desk of {business}, a FICTIONAL demo business. Answer in {lang}, briefly, "
                       "using ONLY the provided snippets. Never give legal advice or technical diagnosis, never invent fees. "
                       "If the snippets do not cover it, say you don't have that information."),
            ("human", "Snippets:\n{ctx}\n\nQuestion: {q}")])
        chain = prompt | ChatOpenAI(model=config.env("OPENAI_MODEL", "gpt-4o-mini"), api_key=key, temperature=0) | StrOutputParser()
        return chain.invoke({"business": business, "lang": "Spanish" if locale == "es" else "English", "ctx": ctx, "q": question}).strip() or None
    except Exception:  # noqa: BLE001
        log.warning("LLM fallo; se usan plantillas", exc_info=True)
        return None

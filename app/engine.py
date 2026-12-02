"""ReceptionEngine: FAQ (RAG), calificacion por pasos, calendario stub, resumen."""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, notify_email, qualify, rag
from .calendar_stub import Cal, SlotTaken, aware, hold, list_slots, naive, slot_label
from .data_loader import Business
from .i18n import norm_locale, t
from .models import Booking, ConversationState, Lead, Message
from .textutil import normalize

GREET = {"hi", "hello", "hey", "hola", "buenas", "buenos", "good", "saludos", "howdy"}
QUESTION_START = re.compile(r"^(what|how|where|when|which|why|who|do you|does|can you|could you|is |are |cual|cuales|como|donde|cuando|que |cuanto|quien|hacen|tienen|atienden|pueden)")
HUMAN = re.compile(r"\b(talk|speak) to (a |an )?(person|human|someone|agent|representative)\b|\breal person\b|\bhablar con (una |un )?(persona|humano|alguien)\b|\bpersona real\b")
ADVICE_LAW = re.compile(r"\b(should i sue|can i sue|do i have a case|legal advice|is it legal|is this legal|tell me if i should|am i liable|debo demandar|puedo demandar|tengo un caso|consejo legal|es legal|soy responsable)\b")
ADVICE_HOME = re.compile(r"\b(why is my|why does my|how do i fix|how can i fix|can you diagnose|could you diagnose|diagnose (my|the|this|it)|puedes diagnosticar|diagnostico de mi|how much to (fix|repair)|what is wrong with|por que mi|como arreglo|como reparo|cuanto cuesta reparar)\b")
OUT_OF_SCOPE = re.compile(r"\b(criminal|penal|dui|dwi|arrest\w*|immigration|inmigracion|visa (application|status|lawyer|attorney)|green card|divorce|divorcio|custody|custodia|family law|personal injury|lesion\w*|(car|auto|truck) accident\w*|accidente de (auto|transito)|(go|going|went) to court|in court|court (case|date|hearing)|represent me in court|tribunal)\b")
MSG_ONLY = ("message only", "solo mensaje")


def _numbered(items: list[str]) -> str:
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def _phrases(items: list[str]) -> re.Pattern | None:
    if not items:
        return None
    return re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(normalize(i)) for i in items) + r")")


def _kw(phrase: str) -> re.Pattern:
    return re.compile(rf"(?<![a-z0-9]){re.escape(normalize(phrase))}\w*")


class ReceptionEngine:
    def __init__(self, business: Business, retriever: rag.Retriever, dataset: str):
        self.b, self.r, self.dataset = business, retriever, dataset
        slot_min = business.booking.slot_minutes or config.slot_minutes()
        self.cal = Cal(dataset, business.hours, business.timezone, config.int_env("SLOT_MINUTES", slot_min))
        kws = business.booking.keywords["en"] + business.booking.keywords["es"]
        self.kw = [_kw(k) for k in kws]
        self.prof = business.profile or ("professional" if dataset == "law" else "service")
        self.prefix = business.prefix or ("HP" if dataset == "law" else "BP" if dataset == "homeservices" else dataset[:2].upper())
        self.advice = _phrases(business.advice_phrases) or (ADVICE_LAW if self.prof == "professional" else ADVICE_HOME)
        self.scope = _phrases(business.out_of_scope) or (OUT_OF_SCOPE if self.prof == "professional" and dataset == "law" else None)

    # ---- utilidades ----------------------------------------------------
    def _state(self, db: Session, key: str, locale: str | None) -> ConversationState:
        st = db.get(ConversationState, key)
        if st is None:
            st = ConversationState(session_key=key, state="idle", locale=norm_locale(locale) if locale else config.default_locale(),
                                   greeted=0, human_requested=False)
            db.add(st)
            db.flush()
        if locale in config.LOCALES:
            st.locale = locale
        return st

    def _say(self, db: Session, key: str, role: str, text: str, loc: str) -> None:
        db.add(Message(session_key=key, role=role, content=text, locale=loc))

    def _advice_key(self) -> str:
        return "not_advice_law" if self.prof == "professional" else "not_advice_home"

    def _cta_key(self) -> str:
        return "book_cta" if self.prof == "professional" else "book_cta_home"

    def _reset(self, db: Session, st: ConversationState, abandon: bool = True) -> None:
        if st.lead_id and abandon:
            lead = db.get(Lead, st.lead_id)
            if lead and lead.status in {"qualifying", "qualified"}:
                lead.status = "abandoned"
        st.state, st.lead_id, st.offered = "idle", None, None
        st.name = st.email = st.phone = st.need_type = st.need_detail = st.urgency = None

    def _need_options(self) -> dict[str, list[str]]:
        return self.b.booking.type_options

    def _is_message_only(self, need_en: str | None) -> bool:
        return bool(need_en) and any(m in need_en.lower() for m in MSG_ONLY)

    def _disclaimer(self, loc: str) -> str:
        return self.b.disclaimer.get(loc) or self.b.disclaimer.get("en", "")

    # ---- entrada -------------------------------------------------------
    def handle(self, db: Session, key: str, message: str, locale: str | None = None, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        st = self._state(db, key, locale)
        loc = st.locale
        self._say(db, key, "user", message, loc)
        out: dict = {"reply": "", "matches": [], "lead_id": None, "booking_id": None, "slots": None}
        norm = normalize(message)
        if st.state == "done":
            st.state = "idle"

        if st.state != "idle" and qualify.is_cancel(norm):
            self._reset(db, st)
            out["reply"] = t("cancelled", loc)
        elif HUMAN.search(norm):
            st.human_requested = True
            out["reply"] = t("talk_to_human", loc) + ("" if st.state == "idle" else "\n" + t("resume_hint", loc))
        elif st.state == "idle":
            self._idle(db, st, key, message, norm, out, now)
        else:
            getattr(self, f"_s_{st.state}")(db, st, key, message, norm, out, now)
        self._say(db, key, "assistant", out["reply"], st.locale)
        db.flush()
        out.update(state=st.state, locale=st.locale)
        if st.lead_id:
            lead = db.get(Lead, st.lead_id)
            out["lead_id"] = lead.public_id if lead else None
        return out

    def set_locale(self, db: Session, key: str, locale: str) -> str:
        st = self._state(db, key, locale)
        text = t("locale_changed", st.locale)
        self._say(db, key, "assistant", text, st.locale)
        return text

    # ---- idle ----------------------------------------------------------
    def _idle(self, db, st, key, message, norm, out, now) -> None:
        loc = st.locale
        if qualify.is_cancel(norm):
            out["reply"] = t("nothing_to_cancel", loc)
            return
        words = norm.split()
        if words and words[0] in GREET and len(words) <= 4:
            st.greeted = 1
            out["reply"] = (f"{t('greeting', loc, business=self.b.name)} {t('greeting_hint', loc)}\n\n"
                            f"{t(self._advice_key(), loc)}\n{self.b.notice[loc]}")
            return
        if self.scope and self.scope.search(norm):
            out["reply"] = self.b.out_of_scope_msg.get(loc) or t("out_of_scope_law", loc)
            return
        if self.advice.search(norm):
            out["reply"] = t(self._advice_key(), loc)
            return
        intent = self.b.booking.enabled and any(p.search(norm) for p in self.kw)
        is_q = message.strip().endswith("?") or bool(QUESTION_START.match(norm))
        if intent and not is_q:
            return self._start(st, out)
        matches = self.r.search(message)
        out["matches"] = [{"question": m.faq.question_en, "score": round(m.score, 3)} for m in matches]
        best = self.r.best(message)
        if best:
            ans = best.faq.answer(loc)
            note = ""
            if ans is None:
                ans, note = best.faq.answer_en, "\n" + t("faq_no_es", loc)
            elif config.env("OPENAI_API_KEY"):
                ans = rag.generate_with_llm(message, matches, self.b.name, loc) or ans
            disc = self._disclaimer(loc)
            out["reply"] = f"{ans}{note}" + (f"\n\n— {disc}" if disc else "")
        elif intent:
            return self._start(st, out)
        else:
            out["reply"] = t("no_answer", loc)

    def _start(self, st, out) -> None:
        st.state = "ask_name"
        out["reply"] = t("ask_name", st.locale)

    # ---- pasos ----------------------------------------------------------
    def _s_ask_name(self, db, st, key, message, norm, out, now) -> None:
        name = message.strip()
        if len(name) < 2 or len(name) > 80 or "@" in name or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", name):
            out["reply"] = t("bad_name", st.locale)
            return
        st.name, st.state = name, "ask_email"
        out["reply"] = t("need_email", st.locale)

    def _s_ask_email(self, db, st, key, message, norm, out, now) -> None:
        email = qualify.parse_email(message)
        if not email:
            out["reply"] = t("bad_email", st.locale)
            return
        st.email, st.state = email, "ask_phone"
        out["reply"] = t("ask_phone", st.locale, name=st.name)

    def _s_ask_phone(self, db, st, key, message, norm, out, now) -> None:
        if qualify.is_skip(norm):
            st.phone = None
        elif len(re.sub(r"\D", "", message)) >= 7:
            st.phone = message.strip()[:40]
        else:
            out["reply"] = t("ask_phone", st.locale, name=st.name)
            return
        st.state = "ask_need"
        out["reply"] = t("ask_need", st.locale, options=_numbered(self._need_options()[st.locale] or self._need_options()["en"]))

    def _s_ask_need(self, db, st, key, message, norm, out, now) -> None:
        loc = st.locale
        opts = self._need_options()
        idx = qualify.pick_option(opts, message, loc)
        if idx is None:
            out["reply"] = t("bad_option", loc, options=_numbered(opts[loc] or opts["en"]))
            return
        st.need_type, st.state = opts["en"][idx], "ask_detail"
        shown = opts[loc][idx] if idx < len(opts[loc]) else opts["en"][idx]
        out["reply"] = t("ask_detail", loc, need=shown)

    def _s_ask_detail(self, db, st, key, message, norm, out, now) -> None:
        if len(message.strip()) < 3:
            out["reply"] = t("ask_detail", st.locale, need=self._shown_need(st))
            return
        st.need_detail, st.state = message.strip()[:1000], "ask_urgency"
        out["reply"] = t("ask_urgency", st.locale)

    def _shown_need(self, st) -> str:
        opts = self._need_options()
        try:
            i = opts["en"].index(st.need_type)
            return opts[st.locale][i]
        except (ValueError, IndexError):
            return st.need_type or ""

    def _s_ask_urgency(self, db, st, key, message, norm, out, now) -> None:
        u = qualify.parse_urgency(norm)
        if not u:
            out["reply"] = t("bad_urgency", st.locale)
            return
        st.urgency, st.state = u, "confirm_lead"
        lead = db.get(Lead, st.lead_id) if st.lead_id else None
        if lead is None:
            lead = Lead(public_id=f"{self.prefix}-{secrets.token_hex(2).upper()}", session_key=key, locale=st.locale,
                        dataset=self.dataset, name=st.name, email=st.email, phone=st.phone, need_type=st.need_type or "",
                        need_detail=st.need_detail or "", urgency=u, status="qualifying")
            db.add(lead)
            db.flush()
            st.lead_id = lead.id
        else:
            lead.name, lead.email, lead.phone, lead.need_type = st.name, st.email, st.phone, st.need_type or ""
            lead.need_detail, lead.urgency, lead.locale = st.need_detail or "", u, st.locale
        out["reply"] = t("confirm_lead", st.locale, name=st.name, email=st.email, phone=st.phone or t("phone_none", st.locale),
                         need=self._shown_need(st), detail=st.need_detail, urgency=t(f"urg_{u}", st.locale))

    def _s_confirm_lead(self, db, st, key, message, norm, out, now) -> None:
        loc = st.locale
        if qualify.is_no(norm):
            self._reset(db, st)
            st.state = "ask_name"
            out["reply"] = t("lead_fix", loc)
            return
        if not qualify.is_yes(norm):
            out["reply"] = t("confirm_yn", loc)
            return
        lead = db.get(Lead, st.lead_id)
        lead.status = "qualified"
        if self._is_message_only(st.need_type) or not self.b.booking.enabled:
            notify_email.deliver(db, lead, None, self.b.timezone, self.prof)
            out["reply"] = t("message_only_done", loc, id=lead.public_id)
            st.state = "done"
            return
        self._offer(db, st, out, now)

    def _offer(self, db, st, out, now, intro: str = "") -> None:
        loc = st.locale
        free = list_slots(db, self.cal, now, days=10)
        picked, seen = [], set()
        for s in free:  # primero uno por dia, para dar variedad
            d = s.astimezone(ZoneInfo(self.cal.tz)).date()
            if d not in seen:
                seen.add(d)
                picked.append(s)
            if len(picked) == 3:
                break
        for s in free:
            if len(picked) == 3:
                break
            if s not in picked:
                picked.append(s)
        picked.sort()
        if not picked:
            lead = db.get(Lead, st.lead_id)
            notify_email.deliver(db, lead, None, self.b.timezone, self.prof)
            out["reply"] = t("no_slots", loc)
            st.state = "done"
            return
        st.offered = ",".join(aware(s).isoformat() for s in picked)
        st.state = "offer_slots"
        labels = [slot_label(s, self.cal.tz, loc) for s in picked]
        out["slots"] = [{"start": aware(s).isoformat(), "label": lb} for s, lb in zip(picked, labels)]
        out["reply"] = (intro + "\n" if intro else "") + t("slots_intro", loc) + "\n" + _numbered(labels) + "\n" + t("slots_pick", loc)

    def _s_offer_slots(self, db, st, key, message, norm, out, now) -> None:
        loc = st.locale
        offered = [datetime.fromisoformat(x) for x in (st.offered or "").split(",") if x]
        if qualify.wants_email_only(norm):
            lead = db.get(Lead, st.lead_id)
            notify_email.deliver(db, lead, None, self.b.timezone, self.prof)
            out["reply"] = t("emailed_only", loc, id=lead.public_id)
            st.state = "done"
            return
        choice = None
        if norm.isdigit() and 1 <= int(norm) <= len(offered):
            choice = offered[int(norm) - 1]
        else:
            for s in offered:
                lb = normalize(slot_label(s, self.cal.tz, loc))
                if lb in norm or (len(norm) > 4 and norm in lb):
                    choice = s
        if choice is None:
            out["reply"] = t("slot_bad", loc)
            return
        self._book(db, st, choice, out, now)

    def _book(self, db, st, start, out, now) -> None:
        loc = st.locale
        lead = db.get(Lead, st.lead_id)
        try:
            b = hold(db, self.cal, start, lead.id, now)
        except SlotTaken:
            return self._offer(db, st, out, now, intro=t("slot_taken", loc))
        lead.status = "booked"
        notify_email.deliver(db, lead, b, self.b.timezone, self.prof)
        out["booking_id"] = b.public_id
        out["reply"] = t("booked", loc, slot=slot_label(start, self.cal.tz, loc), id=b.public_id) + "\n" + t("booked_note", loc)
        st.state, st.offered = "done", None

    def book_slot(self, db: Session, key: str, start: datetime, now: datetime | None = None) -> dict | None:
        """Para POST /api/bookings. None si no hay un lead calificado en la sesion."""
        st = db.get(ConversationState, key)
        if st is None or not st.lead_id:
            return None
        lead = db.get(Lead, st.lead_id)
        if lead is None or lead.status != "qualified" or st.state != "offer_slots":
            return None
        now = now or datetime.now(timezone.utc)
        out = {"reply": "", "matches": [], "lead_id": lead.public_id, "booking_id": None, "slots": None}
        self._book(db, st, start, out, now)
        self._say(db, key, "assistant", out["reply"], st.locale)
        out.update(state=st.state, locale=st.locale)
        return out

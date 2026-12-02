from __future__ import annotations

import hmac
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, db, notify_email, seed
from .calendar_stub import aware, list_slots, slot_label
from .data_loader import load_business
from .engine import ReceptionEngine
from .i18n import LANDING, norm_locale, t, ui_strings
from .models import Booking, ConversationState, Lead, Message
from .rag import Retriever
from .security import LoginLimiter, RateLimiter, SessionStore, client_ip, is_https

log = logging.getLogger("app")
COOKIE = "inbox_auth"


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)
    locale: str | None = None

    @field_validator("message")
    @classmethod
    def _nb(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("empty")
        return v


class LocaleIn(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    locale: str = Field(pattern="^(en|es)$")


class BookIn(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    slot_start: datetime


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db.reset_engine()
        db.init_db()
        biz = load_business(config.faq_path())
        ds = config.dataset_name()
        app.state.biz, app.state.dataset = biz, ds
        app.state.engine = ReceptionEngine(biz, Retriever(biz.faqs), ds)
        if config.flag("SEED_ON_EMPTY"):
            with db.session_scope() as s:
                seed.seed_if_empty(s, app.state.engine.cal, app.state.engine.prefix, biz.booking.type_options["en"][:2])
        yield

    app = FastAPI(title="AI receptionist (fictional demo)", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=config.BASE_DIR / "static"), name="static")
    templates = Jinja2Templates(directory=config.BASE_DIR / "templates")

    def ct(d):
        return aware(d).astimezone(ZoneInfo(config.timezone())).strftime("%Y-%m-%d %H:%M CT") if d else ""

    templates.env.filters["ct"] = ct
    templates.env.globals["t"] = t

    def eng() -> ReceptionEngine:
        return app.state.engine

    def lang_of(request: Request) -> str:
        q = request.query_params.get("lang")
        loc = q or request.cookies.get("lang") or config.default_locale()
        return norm_locale(loc)

    login_limiter, sessions = LoginLimiter(), SessionStore()
    api_limiter = RateLimiter(config.int_env("RATE_LIMIT_PER_MINUTE", 60))

    def throttle(request: Request) -> None:
        if not api_limiter.hit(client_ip(request)):
            raise HTTPException(429, "Too many requests; try again in a minute")

    def require_inbox(request: Request) -> None:
        pw = config.env("INBOX_PASSWORD")
        if not pw:
            raise HTTPException(401, "Inbox locked: set INBOX_PASSWORD")
        supplied = request.headers.get("x-inbox-password", "")
        ip = client_ip(request)
        if login_limiter.blocked(ip):
            raise HTTPException(429, "Too many attempts; wait a few minutes")
        if sessions.valid(request.cookies.get(COOKIE)):
            return
        if supplied and hmac.compare_digest(supplied, pw):
            return
        if supplied:
            login_limiter.fail(ip)
        raise HTTPException(401, "Unauthorized")

    def result(out: dict, sid: str) -> dict:
        b = app.state.biz
        return {"reply": out["reply"], "session_id": sid, "state": out["state"], "locale": out["locale"],
                "lead_id": out["lead_id"], "booking_id": out["booking_id"], "matches": out["matches"],
                "fiction_notice": t("banner", out["locale"]), "slots": out["slots"]}

    # ---- pages ---------------------------------------------------------
    @app.get("/", response_class=HTMLResponse)
    def landing(request: Request):
        loc = lang_of(request)
        b, ds = app.state.biz, app.state.dataset
        resp = templates.TemplateResponse(request, "landing.html", {
            "b": b, "ds": ds, "loc": loc, "copy": b.landing.get(loc) or (LANDING.get(ds) or LANDING["law"])[loc], "ui": ui_strings(loc)})
        resp.set_cookie("lang", loc, samesite="lax")
        return resp

    @app.get("/widget", response_class=HTMLResponse)
    def widget(request: Request):
        loc = lang_of(request)
        return templates.TemplateResponse(request, "widget.html", {
            "b": app.state.biz, "loc": loc, "ui": ui_strings(loc), "ds": app.state.dataset})

    # ---- API -----------------------------------------------------------
    @app.get("/health")
    def health():
        return {"ok": True, "business": app.state.biz.name, "dataset": app.state.dataset, "faq_count": len(app.state.biz.faqs),
                "llm_enabled": bool(config.env("OPENAI_API_KEY")), "smtp_configured": notify_email.smtp_configured()}

    @app.get("/api/info")
    def info(locale: str = "en"):
        loc, b = norm_locale(locale), app.state.biz
        return {"business": b.name, "city": b.city, "address": b.address, "phone": b.phone, "dataset": app.state.dataset,
                "disclaimer": b.disclaimer.get(loc, ""), "fiction_notice": t("banner", loc), "locale": loc,
                "strings": {l: ui_strings(l) for l in config.LOCALES},
                "need_options": b.booking.type_options, "timezone": b.timezone}

    @app.post("/api/chat", dependencies=[Depends(throttle)])
    def chat(body: ChatIn, s: Session = Depends(db.get_db)):
        sid = body.session_id or str(uuid.uuid4())
        loc = body.locale if body.locale in config.LOCALES else None
        return result(eng().handle(s, sid, body.message, loc), sid)

    @app.post("/api/locale", dependencies=[Depends(throttle)])
    def set_locale(body: LocaleIn, s: Session = Depends(db.get_db)):
        text = eng().set_locale(s, body.session_id, body.locale)
        st = s.get(ConversationState, body.session_id)
        return {"reply": text, "session_id": body.session_id, "locale": body.locale, "state": st.state if st else "idle",
                "fiction_notice": t("banner", body.locale)}

    @app.get("/api/slots")
    def slots(need_type: str = "", locale: str = "en", from_: str | None = Query(None, alias="from"),
              s: Session = Depends(db.get_db)):
        loc = norm_locale(locale)
        try:
            start = date.fromisoformat(from_) if from_ else None
        except ValueError:
            raise HTTPException(422, "from must be YYYY-MM-DD")
        free = list_slots(s, eng().cal, days=7, start_date=start, limit=8)
        return {"slots": [{"start": aware(x).isoformat(), "label": slot_label(x, eng().cal.tz, loc)} for x in free],
                "timezone": eng().cal.tz, "note": t("slots_intro", loc)}

    @app.post("/api/bookings", dependencies=[Depends(throttle)])
    def bookings(body: BookIn, s: Session = Depends(db.get_db)):
        out = eng().book_slot(s, body.session_id, body.slot_start)
        if out is None:
            raise HTTPException(409, t("need_lead_first", "en"))
        return result(out, body.session_id)

    # ---- inbox ---------------------------------------------------------
    @app.post("/inbox/login")
    async def login(request: Request):
        form = await request.form()
        pw = config.env("INBOX_PASSWORD")
        ip = client_ip(request)
        ctx = {"b": app.state.biz, "login": True, "error": True}
        if login_limiter.blocked(ip):
            return templates.TemplateResponse(request, "inbox.html", {**ctx, "blocked": True}, status_code=429)
        if not pw or not hmac.compare_digest(str(form.get("password", "")), pw):
            login_limiter.fail(ip)
            return templates.TemplateResponse(request, "inbox.html", ctx, status_code=401)
        login_limiter.reset(ip)
        r = RedirectResponse("/inbox", status_code=303)
        r.set_cookie(COOKIE, sessions.create(), httponly=True, samesite="strict", secure=is_https(request), max_age=8 * 3600)
        return r

    @app.get("/inbox", response_class=HTMLResponse)
    def inbox(request: Request, s: Session = Depends(db.get_db)):
        try:
            require_inbox(request)
        except HTTPException as e:
            return templates.TemplateResponse(request, "inbox.html", {
                "b": app.state.biz, "login": True, "error": False, "locked": not config.env("INBOX_PASSWORD")}, status_code=e.status_code)
        leads = s.scalars(select(Lead).order_by(Lead.id.desc()).limit(100)).all()
        books = s.scalars(select(Booking).order_by(Booking.start_at).limit(100)).all()
        by_id = {l.id: l for l in leads}
        humans = s.scalars(select(ConversationState).where(ConversationState.human_requested.is_(True))).all()
        return templates.TemplateResponse(request, "inbox.html", {
            "b": app.state.biz, "login": False, "leads": leads, "books": books, "by_id": by_id, "humans": humans})

    @app.post("/api/jobs/resend-summary/{lead_id}", dependencies=[Depends(require_inbox)])
    def resend(lead_id: str, s: Session = Depends(db.get_db)):
        lead = s.scalar(select(Lead).where(Lead.public_id == lead_id))
        if lead is None and lead_id.isdigit():
            lead = s.get(Lead, int(lead_id))
        if lead is None:
            raise HTTPException(404, "Lead not found")
        booking = s.scalar(select(Booking).where(Booking.lead_id == lead.id, Booking.status == "held"))
        row = notify_email.deliver(s, lead, booking, app.state.biz.timezone, app.state.engine.prof)
        return {"lead_id": lead.public_id, "sent": row.sent, "path": row.path}

    return app


app = create_app()

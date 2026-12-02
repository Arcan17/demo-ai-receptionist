# AI receptionist for a small business (fictional demo)

> **FICTIONAL DEMO DATA.** Harbor & Pike PLLC and BrightPath Home Services do not exist. Addresses, phone numbers, fees and policies are invented. Nothing here is a real appointment, legal advice or a technical diagnosis. The calendar is a stub.

*Nota en español: spec y autoría en español; el producto está en inglés, con un interruptor EN/ES.*

## What the demo shows

An embeddable chat widget that acts as a virtual front desk:

- Answers FAQs from a Markdown file (TF-IDF retrieval, no API key needed; never invents fees).
- Qualifies the visitor: name, email, phone (optional), need, details, urgency, then confirms back.
- Offers 3 slots from a **demo calendar** (stored in the database, no double booking) and holds one.
- Writes an email-style summary for the owner (SMTP if configured, otherwise `data/exports/summaries/`).
- EN | ES toggle (default English). Switching mid-conversation keeps the state.
- Two datasets: `law` (Harbor & Pike PLLC) and `homeservices` (BrightPath Home Services).
- It never gives legal advice or remote technical diagnosis, and says so.

## Requirements

Python 3.12+ (the Dockerfile uses 3.13-slim) or Docker. No API keys needed.

## Run (one command)

First time:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

After that:

```bash
uvicorn app.main:app --reload --port 8000
```

Docker (app + Postgres 16, seeded with 2 example leads/bookings):

```bash
docker compose up --build
DEMO_DATASET=homeservices docker compose up --build
```

Open http://127.0.0.1:8000. Staff inbox: `/inbox` — the default password `demo-inbox` is **for local demo only**; set `INBOX_PASSWORD` (an empty value locks the inbox).

## Switching datasets

`DEMO_DATASET=homeservices uvicorn app.main:app --port 8000` (aliases: `law|legal|harbor|firm`, `homeservices|home|brightpath|hvac`). Use `FAQ_PATH` to point to your own Markdown. Format: see `data/law_firm.md` (bilingual FAQs use `### English question`, `#### es: question`, English answer, `#### es: answer`).

## Embedding the widget

```html
<script src="http://127.0.0.1:8000/static/widget.js" data-api="http://127.0.0.1:8000" async></script>
```

Optional `data-lang="es"`. The loader injects an iframe to `/widget`, so the widget's CSS is isolated from the host page. Use HTTPS in production. Because the widget runs inside the iframe served by the same host as the API, no CORS configuration is needed.

## Environment

See `.env.example`: `DEMO_DATASET`, `FAQ_PATH`, `DATABASE_URL`, `DEFAULT_LOCALE`, `TIMEZONE`, `SLOT_MINUTES`, `OPENAI_API_KEY` (optional FAQ phrasing with LangChain, restricted to retrieved snippets, falls back to templates), `SMTP_*`, `BUSINESS_INBOX`, `INBOX_PASSWORD`.

## Endpoints

| Method | Path | Use |
| --- | --- | --- |
| GET | `/` · `/widget` | Landing (EN/ES via `?lang=`) · chat panel for the iframe |
| POST | `/api/chat` | `{message, session_id?, locale?}` |
| POST | `/api/locale` | `{session_id, locale}` |
| GET | `/api/slots` | `?from=YYYY-MM-DD&need_type=` next 5–8 free demo slots |
| POST | `/api/bookings` | `{session_id, slot_start}` (the "tap a time" button) |
| GET | `/api/info` · `/health` | Business info and UI strings · status |
| GET | `/inbox` | Leads, bookings, "asked for a person" (password) |
| POST | `/api/jobs/resend-summary/{lead_id}` | Regenerate the summary (password) |

## Tests

```bash
pytest -q
```

SQLite temp DB, no network, no API keys.

## Limitations

No voice, no Google Calendar (stub only; a real calendar or CRM is a paid extension), no legal advice, no real dispatch. Inbox is a single shared password (5 failed attempts lock the IP for 5 minutes; the session is a random 8-hour token, `Secure` cookie under HTTPS). API calls are limited to 60/min per IP (`RATE_LIMIT_PER_MINUTE`); limits are per process, so use a shared store if you run several instances. Slots ignore federal holidays. Lunch 12:00–1:00 p.m. is never offered. Dates are stored as UTC and shown in Central Time.

## Deploy and costs

Railway, Render or Fly.io on a free/hobby plan: one web service plus Postgres (with SQLite the disk may be ephemeral on Render). Demo cost: USD 0–5/month; optional LLM USD 1–8/month; SMTP via a transactional provider or just local artifacts. Paid extensions: Google Calendar/Calendly, Twilio voice/SMS, Clio or Housecall Pro, inbox authentication.

## 2-minute demo script (English unless the prospect prefers Spanish)

1. **0:00–0:15** Open `/`. Point to the fictional-data banner and the widget. “This is what a visitor sees on the firm’s site. We can drop this widget on any page with one script tag.”
2. **0:15–0:40** “What areas do you handle?” then “How much is a consult?” Answers come from the firm’s FAQ file, not a model inventing fees.
3. **0:40–1:20** “I need to form an LLC.” Give name, email, a short detail, urgency, confirm, and book a slot. Read the confirmation aloud, including that it is a demo hold.
4. **1:20–1:40** Flip the toggle to ES, ask “¿Cuál es el horario?” and show the Spanish reply. Flip back for an English-only prospect.
5. **1:40–2:00** Open `/inbox` and the exported summary. “When you’re ready, we swap this FAQ for yours, point the calendar to the tool you already use, and put the widget on your site. Model and hosting are billed on your accounts. I can also show the same product as a home-services dispatcher.”

## Reference pricing

USD 800–1,800 per project depending on scope (CLP 950 = USD 1, referential); optional retainer USD 100–250/month. The client pays LLM, hosting and any future telephony/calendar subscriptions. The bot does **not** give legal advice or final repair quotes; for a law firm, have the firm’s own attorney approve the FAQ and disclaimers.

## New client (content only)

The engine stays untouched. For a new business:

1. Copy `data/_template_client.md` to `data/mybusiness.md` and replace the name, hours, FAQs, booking options and bilingual texts.
2. In the same file, set `Profile` (`professional` for consults, `service` for field visits), `Advice_phrases` (what the bot must never answer), `Out_of_scope`, and the landing copy (`Headline_*`, `Sub_*`, `Bullets_*`).
3. Run with `DEMO_DATASET=mybusiness` (or `FAQ_PATH=/path/file.md`).

`tests/test_new_client.py` checks that a new file works without editing `app/`.

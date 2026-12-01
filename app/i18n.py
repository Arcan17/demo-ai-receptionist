"""Diccionario EN/ES de la UI y de las plantillas del bot. El ingles es canonico."""
from __future__ import annotations

LOCALES = ("en", "es")

STRINGS: dict[str, dict[str, str]] = {
    # --- UI ---
    "widget_title": {"en": "Front desk", "es": "Recepción"},
    "placeholder": {"en": "Type a message…", "es": "Escribe un mensaje…"},
    "send": {"en": "Send", "es": "Enviar"},
    "toggle_label": {"en": "Language", "es": "Idioma"},
    "banner": {
        "en": "FICTIONAL DEMO DATA — This business does not exist. Nothing here is a real appointment or legal/technical advice.",
        "es": "DATOS FICTICIOS — Este negocio no existe. Nada de esto es una cita, un consejo legal ni un diagnóstico real."},
    "greeting_hint": {
        "en": "I can answer common questions, take a few details, and hold a time on our demo calendar.",
        "es": "Puedo responder preguntas frecuentes, tomar algunos datos y dejar un horario en el calendario de demostración."},
    "book_cta": {"en": "Book a consult", "es": "Reservar una consulta"},
    "book_cta_home": {"en": "Book a visit", "es": "Reservar una visita"},
    "talk_human_btn": {"en": "Talk to a person", "es": "Hablar con una persona"},
    # --- mensajes del bot ---
    "greeting": {
        "en": "Hi! I’m the virtual front desk for {business} (a demo).",
        "es": "¡Hola! Soy la recepción virtual de {business} (una demo)."},
    "not_advice_law": {
        "en": "I am not a lawyer and I cannot give legal advice. I can collect information and book a consult request.",
        "es": "No soy abogado y no puedo dar consejo legal. Puedo tomar datos y dejar una solicitud de consulta."},
    "not_advice_home": {
        "en": "I cannot diagnose a system remotely or quote a final price. I can collect details and hold a visit request.",
        "es": "No puedo diagnosticar a distancia ni dar un precio final. Puedo tomar datos y dejar una solicitud de visita."},
    "out_of_scope_law": {
        "en": "That is outside what this firm handles in this demo (criminal, immigration, family law, personal injury or court representation), and I can’t give legal advice. I can take a message for a person to follow up, or help with business formation, contracts or commercial leases.",
        "es": "Eso está fuera de lo que atiende esta firma en la demo (penal, inmigración, familia, lesiones personales o representación en tribunales), y no puedo dar consejo legal. Puedo dejar un mensaje para que una persona te contacte, o ayudarte con constitución de empresas, contratos o arriendos comerciales."},
    "slots_intro": {
        "en": "Here are some upcoming times (Central Time). These are demo slots, not a live calendar.",
        "es": "Estos son algunos horarios próximos (hora del Centro). Son cupos de demostración, no un calendario real."},
    "slots_pick": {
        "en": "Reply with a number, or tap a time. Or say “just have someone email me”.",
        "es": "Responde con un número o toca un horario. O di “que me escriban por correo”."},
    "booked": {
        "en": "You’re all set. We held {slot} CT. A teammate would confirm this in a real firm. Your reference is {id}.",
        "es": "Listo. Dejamos {slot} (hora del Centro). En un negocio real alguien lo confirmaría. Tu referencia es {id}."},
    "booked_note": {
        "en": "This is a request held on a demo calendar, not a real appointment. A summary was prepared for the owner.",
        "es": "Es una solicitud en un calendario de demostración, no una cita real. Se preparó un resumen para el dueño."},
    "need_email": {"en": "What’s the best email to reach you?", "es": "¿Cuál es el mejor correo para contactarte?"},
    "talk_to_human": {
        "en": "I’ll note that you’d like a person to follow up. In this demo, that shows up in the staff inbox.",
        "es": "Dejo anotado que quieres que te contacte una persona. En esta demo aparece en la bandeja del equipo."},
    "email_subject_law": {
        "en": "New consult request — Harbor & Pike PLLC (demo)",
        "es": "Nueva solicitud de consulta — Harbor & Pike PLLC (demo)"},
    "email_subject_home": {
        "en": "New visit request — BrightPath Home Services (demo)",
        "es": "Nueva solicitud de visita — BrightPath Home Services (demo)"},
    # --- FSM ---
    "ask_name": {"en": "Happy to help. What’s your name?", "es": "Con gusto. ¿Cómo te llamas?"},
    "bad_name": {"en": "Could you tell me your name, please?", "es": "¿Me indicas tu nombre, por favor?"},
    "bad_email": {"en": "That doesn’t look like a valid email. Could you try again?", "es": "Ese correo no parece válido. ¿Puedes intentarlo de nuevo?"},
    "ask_phone": {
        "en": "Thanks, {name}. What’s a good phone number? (Say “skip” if you prefer not to share.)",
        "es": "Gracias, {name}. ¿Cuál es un buen número de teléfono? (Di “omitir” si prefieres no compartirlo.)"},
    "ask_need": {"en": "What do you need help with? Reply with a number or the name:\n{options}",
                 "es": "¿En qué necesitas ayuda? Responde con el número o el nombre:\n{options}"},
    "bad_option": {"en": "I didn’t catch that. Please choose one:\n{options}", "es": "No lo entendí. Elige una opción:\n{options}"},
    "ask_detail": {"en": "Got it: {need}. In one line, what’s going on?", "es": "Entendido: {need}. En una línea, ¿qué ocurre?"},
    "ask_urgency": {
        "en": "How soon do you need this? (today / this week / flexible)",
        "es": "¿Para cuándo lo necesitas? (hoy / esta semana / flexible)"},
    "bad_urgency": {"en": "Please answer: today, this week, or flexible.", "es": "Responde: hoy, esta semana o flexible."},
    "confirm_lead": {
        "en": "Here’s what I have:\n• Name: {name}\n• Email: {email}\n• Phone: {phone}\n• Need: {need}\n• Details: {detail}\n• Timing: {urgency}\nIs that right? (yes / no)",
        "es": "Esto es lo que tengo:\n• Nombre: {name}\n• Correo: {email}\n• Teléfono: {phone}\n• Necesidad: {need}\n• Detalle: {detail}\n• Plazo: {urgency}\n¿Es correcto? (sí / no)"},
    "confirm_yn": {"en": "Please answer yes or no.", "es": "Responde sí o no."},
    "lead_fix": {"en": "No problem, let’s redo it. What’s your name?", "es": "Sin problema, lo rehacemos. ¿Cómo te llamas?"},
    "urg_high": {"en": "today", "es": "hoy"},
    "urg_medium": {"en": "this week", "es": "esta semana"},
    "urg_low": {"en": "flexible", "es": "flexible"},
    "phone_none": {"en": "not provided", "es": "no indicado"},
    "slot_bad": {"en": "I didn’t catch which time. Reply 1, 2 or 3.", "es": "No entendí qué horario. Responde 1, 2 o 3."},
    "slot_taken": {
        "en": "Sorry, that time was just taken. Here are some fresh options.",
        "es": "Lo siento, ese horario acaba de tomarse. Aquí hay opciones nuevas."},
    "no_slots": {
        "en": "I don’t see open demo times right now. I’ll pass your details to a person to follow up by email.",
        "es": "No veo horarios de demostración libres ahora. Pasaré tus datos a una persona para que te escriba por correo."},
    "emailed_only": {
        "en": "Done. I passed your details to the owner and someone would email you. Reference: {id}.",
        "es": "Listo. Pasé tus datos al dueño y alguien te escribiría por correo. Referencia: {id}."},
    "message_only_done": {
        "en": "Thanks. I left your message for the team; in a real firm someone would follow up by email. Reference: {id}.",
        "es": "Gracias. Dejé tu mensaje para el equipo; en una firma real alguien te escribiría por correo. Referencia: {id}."},
    "cancelled": {"en": "No problem, I’ve cancelled that. Anything else?", "es": "Sin problema, lo cancelé. ¿Algo más?"},
    "nothing_to_cancel": {"en": "There’s nothing in progress to cancel.", "es": "No hay nada en curso que cancelar."},
    "locale_changed": {"en": "Switched to English. How can I help?", "es": "Cambié a español. ¿En qué te ayudo?"},
    "no_answer": {
        "en": "I don’t have that information. I can take your details for a person to follow up (say “book a consult”) or you can say “talk to a person”.",
        "es": "No tengo esa información. Puedo tomar tus datos para que una persona te contacte (di “reservar una consulta”) o puedes decir “hablar con una persona”."},
    "faq_no_es": {"en": "", "es": "(No Spanish version of this answer yet; showing English.)"},
    "more_help": {"en": "Anything else I can help with?", "es": "¿Algo más en lo que pueda ayudar?"},
    "need_lead_first": {"en": "I need your details first. Say “book a consult” to start.", "es": "Primero necesito tus datos. Di “reservar una consulta” para empezar."},
    "resume_hint": {"en": "Whenever you’re ready, we can continue.", "es": "Cuando quieras, seguimos."},
    # --- resumen por correo ---
    "sum_title": {"en": "New lead", "es": "Nuevo lead"},
    "sum_slot": {"en": "Held slot (demo calendar)", "es": "Horario retenido (calendario demo)"},
    "sum_none": {"en": "none", "es": "ninguno"},
    "sum_transcript": {"en": "Short transcript", "es": "Transcripción breve"},
    "sum_language": {"en": "Language used", "es": "Idioma usado"},
}

# Copy de la landing por dataset.
LANDING = {
    "law": {
        "en": {"headline": "Small-business counsel, without the phone tag.",
               "sub": "Our virtual front desk answers common questions after hours, gathers your details, and holds a consult time.",
               "bullets": ["Business formation, contracts and commercial leases", "Answers from our firm’s FAQ, never invented fees", "Book a consult request in under two minutes"]},
        "es": {"headline": "Asesoría para pequeñas empresas, sin llamadas perdidas.",
               "sub": "Nuestra recepción virtual responde preguntas fuera de horario, toma tus datos y deja un horario de consulta.",
               "bullets": ["Constitución de empresas, contratos y arriendos comerciales", "Respuestas desde las FAQ de la firma, sin honorarios inventados", "Solicita una consulta en menos de dos minutos"]}},
    "homeservices": {
        "en": {"headline": "Plumbing, HVAC and electrical. Booked in minutes.",
               "sub": "Our virtual front desk takes the details, answers common questions, and holds a visit time.",
               "bullets": ["Plumbing, HVAC and electrical crews", "Clear fictional fees: $89 diagnostic, $95 after-hours", "Same-day requests welcome"]},
        "es": {"headline": "Plomería, climatización y electricidad. Agenda en minutos.",
               "sub": "Nuestra recepción virtual toma los datos, responde preguntas frecuentes y deja un horario de visita.",
               "bullets": ["Equipos de plomería, HVAC y electricidad", "Tarifas ficticias claras: $89 diagnóstico, $95 fuera de horario", "Solicitudes para el mismo día"]}},
}


def norm_locale(locale: str | None) -> str:
    return locale if locale in LOCALES else "en"


def t(key: str, locale: str | None = "en", **kw) -> str:
    loc = norm_locale(locale)
    entry = STRINGS.get(key)
    if entry is None:
        raise KeyError(key)
    text = entry.get(loc) or entry["en"]
    return text.format(**kw) if kw else text


def ui_strings(locale: str | None) -> dict[str, str]:
    return {k: t(k, locale) for k in STRINGS if not any(c in STRINGS[k]["en"] for c in "{}")}

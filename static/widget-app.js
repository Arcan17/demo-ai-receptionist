(function () {
  var loc = window.INITIAL.loc, KEY = "recep_session";
  var sid = sessionStorage.getItem(KEY);
  var strings = null;
  var log = document.getElementById("log"), form = document.getElementById("form"), input = document.getElementById("msg");

  function add(text, who) {
    var d = document.createElement("div"); d.className = "b " + who; d.textContent = text; log.appendChild(d); log.scrollTop = log.scrollHeight; return d;
  }
  function showSlots(slots) {
    if (!slots) return;
    var w = document.createElement("div"); w.className = "slots";
    slots.forEach(function (s) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = s.label;
      b.onclick = function () { book(s.start); }; w.appendChild(b);
    });
    log.appendChild(w); log.scrollTop = log.scrollHeight;
  }
  function handle(j) { sid = j.session_id; sessionStorage.setItem(KEY, sid); add(j.reply, "bot"); showSlots(j.slots); }
  async function post(url, body) {
    var r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(r.status); return r.json();
  }
  async function send(text, silent) {
    if (!silent) add(text, "me");
    try { handle(await post("/api/chat", { message: text, session_id: sid, locale: loc })); }
    catch (e) { add("Connection problem. Please try again.", "bot"); }
  }
  async function book(start) {
    try { handle(await post("/api/bookings", { session_id: sid, slot_start: start })); }
    catch (e) { add("Please complete your details first.", "bot"); }
  }
  function apply(l) {
    var u = strings[l]; loc = l;
    document.documentElement.lang = l;
    document.getElementById("banner").textContent = u.banner;
    document.getElementById("tg-label").textContent = u.toggle_label;
    document.getElementById("human").textContent = u.talk_human_btn;
    document.getElementById("send").textContent = u.send;
    input.placeholder = u.placeholder;
    document.querySelectorAll(".lg").forEach(function (b) { b.classList.toggle("on", b.dataset.l === l); });
  }
  document.querySelectorAll(".lg").forEach(function (b) {
    b.onclick = async function () {
      apply(b.dataset.l);
      if (!sid) { sid = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now())); sessionStorage.setItem(KEY, sid); }
      try { var j = await post("/api/locale", { session_id: sid, locale: b.dataset.l }); add(j.reply, "bot"); } catch (e) {}
    };
  });
  form.onsubmit = function (e) { e.preventDefault(); var t = input.value.trim(); if (!t) return; input.value = ""; send(t); };
  document.getElementById("human").onclick = function () { send(strings[loc].talk_human_btn); };
  fetch("/api/info").then(function (r) { return r.json(); }).then(function (i) { strings = i.strings; apply(loc); send(loc === "es" ? "Hola" : "Hi", true); });
})();

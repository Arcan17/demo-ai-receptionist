(function () {
  var s = document.currentScript;
  var api = (s && s.getAttribute("data-api")) || "";
  if (!api) api = location.origin;
  api = api.replace(/\/$/, "");
  var lang = (s && s.getAttribute("data-lang")) || "";
  var btn = document.createElement("button");
  btn.textContent = "💬";
  btn.setAttribute("aria-label", "Open chat");
  btn.style.cssText = "position:fixed;right:20px;bottom:20px;width:56px;height:56px;border-radius:50%;border:0;background:#1f3a5f;color:#fff;font-size:24px;cursor:pointer;z-index:99999;box-shadow:0 4px 14px #0004";
  var frame = document.createElement("iframe");
  frame.src = api + "/widget" + (lang ? "?lang=" + lang : "");
  frame.title = "Front desk chat";
  frame.style.cssText = "position:fixed;right:20px;bottom:88px;width:370px;max-width:calc(100vw - 40px);height:560px;max-height:calc(100vh - 110px);border:0;border-radius:12px;box-shadow:0 8px 30px #0005;background:#fff;z-index:99999;display:none";
  btn.onclick = function () { frame.style.display = frame.style.display === "none" ? "block" : "none"; };
  document.body.appendChild(frame);
  document.body.appendChild(btn);
})();

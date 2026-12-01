document.querySelectorAll(".resend").forEach(function (b) {
  b.onclick = async function () {
    var r = await fetch("/api/jobs/resend-summary/" + b.dataset.id, { method: "POST" });
    document.getElementById("msg").textContent = r.ok ? "Summary regenerated: " + (await r.json()).path : "Failed (session expired?)";
  };
});

(function () {
  // Convert UTC timestamps to visitor local timezone
  document.querySelectorAll("[data-utc]").forEach(function (el) {
    var iso = el.getAttribute("data-utc");
    if (!iso) return;
    var d = new Date(iso);
    if (isNaN(d.getTime())) return;
    el.textContent = d.toLocaleString(document.documentElement.lang === "ar" ? "ar-EG" : "en-GB", {
      weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"
    });
  });

  // Lightweight polling for live scores JSON without rebuilding static HTML
  async function refreshLiveScores() {
    try {
      var res = await fetch("/live-scores.json", { cache: "no-store" });
      if (!res.ok) return;
      var payload = await res.json();
      if (!payload || !Array.isArray(payload.matches)) return;
      payload.matches.forEach(function (m) {
        var scoreEl = document.querySelector('[data-score-id="' + m.id + '"]');
        if (scoreEl && m.score_home !== null && m.score_away !== null) {
          scoreEl.textContent = m.score_home + " - " + m.score_away;
        }
      });
    } catch (e) {
      // Silently ignore offline/missing live JSON
    }
  }
  refreshLiveScores();
})();

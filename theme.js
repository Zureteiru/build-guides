(function () {
  var THEME_KEY = "zure_theme";
  var btn = document.getElementById("theme-btn");
  var current = "light";

  // The visible text names the action, so screen readers must read that text.
  if (btn) {
    btn.removeAttribute("aria-label");
    btn.removeAttribute("aria-pressed");
  }

  function loadTheme() {
    try {
      var saved = window.localStorage.getItem(THEME_KEY);
      if (saved === "dark" || saved === "light") return saved;
    } catch (_) {}
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      return "dark";
    }
    return "light";
  }

  function applyTheme(theme, persist) {
    current = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", current);
    if (btn) btn.textContent = current === "dark" ? "Light mode" : "Dark mode";
    if (persist) {
      try {
        window.localStorage.setItem(THEME_KEY, current);
      } catch (_) {}
    }
  }

  if (btn) {
    btn.addEventListener("click", function () {
      applyTheme(current === "dark" ? "light" : "dark", true);
    });
  }

  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq && typeof mq.addEventListener === "function") {
      mq.addEventListener("change", function (ev) {
        var saved = null;
        try {
          saved = window.localStorage.getItem(THEME_KEY);
        } catch (_) {}
        if (saved !== "dark" && saved !== "light") {
          applyTheme(ev.matches ? "dark" : "light", false);
        }
      });
    }
  }

  applyTheme(loadTheme(), false);
})();

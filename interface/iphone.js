/**
 * Controlador externo do simulador iPhone 14 Pro Max (`iphone.html`).
 * Separado em arquivo próprio para total conformidade com CSP `script-src 'self'` (P2-1).
 */
document.addEventListener("DOMContentLoaded", () => {
  const chassis = document.getElementById("chassis");
  const btnPortrait = document.getElementById("btn-portrait");
  const btnLandscape = document.getElementById("btn-landscape");
  const btnReload = document.getElementById("btn-reload");
  const specLabel = document.getElementById("spec-label");
  const frame = document.getElementById("app-frame");

  function setOrientacao(landscape) {
    if (!chassis || !btnPortrait || !btnLandscape || !specLabel) return;
    chassis.classList.toggle("landscape", landscape);
    btnPortrait.classList.toggle("active", !landscape);
    btnLandscape.classList.toggle("active", landscape);
    specLabel.textContent = landscape
      ? "932 × 430 pt · 127.0.0.1:8765"
      : "430 × 932 pt · 127.0.0.1:8765";
  }

  if (btnPortrait) btnPortrait.addEventListener("click", () => setOrientacao(false));
  if (btnLandscape) btnLandscape.addEventListener("click", () => setOrientacao(true));
  if (btnReload && frame) {
    btnReload.addEventListener("click", () => {
      if (frame.contentWindow) frame.contentWindow.location.reload();
    });
  }

  if (frame) {
    frame.addEventListener("load", () => {
      const syncTema = () => {
        try {
          const doc = frame.contentDocument;
          if (!doc) return;
          const dark = doc.documentElement.getAttribute("data-theme") === "dark";
          const bg = dark ? "#000000" : "#f5f5f7";
          const fg = dark ? "#f5f5f7" : "#1d1d1f";
          const bar = dark ? "rgba(245,245,247,0.35)" : "rgba(29,29,31,0.28)";
          document.getElementById("ios-status").style.background = bg;
          document.getElementById("ios-status").style.color = fg;
          document.getElementById("ios-home").style.background = bg;
          document.querySelector(".ios-homebar").style.background = bar;
        } catch (_) {}
      };
      syncTema();
      try {
        const obs = new MutationObserver(syncTema);
        obs.observe(frame.contentDocument.documentElement, {
          attributes: true,
          attributeFilter: ["data-theme"],
        });
      } catch (_) {}
    });
  }
});

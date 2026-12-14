/* Small global helpers for the child-friendly learning world. */
(() => {
  const path = window.location.pathname;
  const body = document.body;
  body.classList.add("learning-world");
  if (path === "/lesson") {
    const category = new URLSearchParams(window.location.search).get("category") || "animals";
    const forest = ["animals", "stories", "family"];
    const night = ["songs", "routine"];
    body.dataset.learningTheme = forest.includes(category) ? "forest" : night.includes(category) ? "night" : "day";
  } else {
    body.dataset.learningTheme = "day";
  }
  // Mobile browsers require audio to be unlocked by a real user gesture.
  let unlocked = false;
  document.addEventListener("pointerdown", () => {
    if (unlocked) return;
    unlocked = true;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) {
        const context = new AudioCtx();
        if (context.state === "suspended") context.resume();
      }
    } catch (_) { /* audio remains optional */ }
  }, {once:true, passive:true});
})();

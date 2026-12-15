// Shared by the editor preview and the viewer so both always look the same.
const PRESETS = {
  candle: "radial-gradient(ellipse at 50% 30%, #6b4423 0%, #2a170b 60%, #0d0703 100%)",
  rose: "linear-gradient(160deg, #c98b8b 0%, #7a3f4d 55%, #2e1620 100%)",
  midnight: "linear-gradient(170deg, #23304f 0%, #111a30 55%, #070b16 100%)",
  sepia: "linear-gradient(160deg, #b9955f 0%, #6e5230 55%, #2b1f10 100%)",
};

function applyTheme(scene, cfg) {
  let bg;
  if (cfg.bg_mode === "upload" && cfg.bg_file) bg = `url(/uploads/${cfg.bg_file})`;
  else if (cfg.bg_mode === "preset") bg = PRESETS[cfg.preset] || PRESETS.candle;
  else bg = "url(/static/default-bg.jpg)";
  scene.style.setProperty("--bg", bg);
  scene.style.setProperty("--dark", cfg.darkness / 100);
  scene.style.setProperty("--blur", cfg.blur + "px");
  scene.dataset.paper = cfg.paper;
  scene.dataset.grain = cfg.grain ? "on" : "off";
}

// The interface pieces the room and the bake-off share: symbols, level bars, segmented controls, the alert, notices
// and the split-view divider. app.js runs the interview; this file only decides how things look and respond.

// Symbols from Rune Icons' outline set (runeicons.com, Apache 2.0, no attribution required), reduced to geometry
// so .sym sets color and weight. The few Rune doesn't have are drawn on its grid and marked below.
const ICONS = {
  coding: '<path d="M18 16L22 12L18 8M6 8L2 12L6 16M14.5 4L9.5 20"/>',
  lld: '<path d="M20 14.28L21.5 15.13C21.65 15.22 21.78 15.34 21.87 15.5C21.96 15.65 22.01 15.82 22.01 16C22.01 16.18 21.96 16.35 21.87 16.5C21.78 16.66 21.65 16.78 21.5 16.87L13 21.74C12.7 21.92 12.35 22.01 12 22.01C11.65 22.01 11.3 21.92 11 21.74L2.5 16.87C2.35 16.78 2.22 16.66 2.13 16.5C2.04 16.35 1.99 16.18 1.99 16C1.99 15.82 2.04 15.65 2.13 15.5C2.22 15.34 2.35 15.22 2.5 15.13L4 14.28M13 13.74C12.7 13.92 12.35 14.01 12 14.01C11.65 14.01 11.3 13.92 11 13.74L2.5 8.87C2.35 8.78 2.22 8.66 2.13 8.5C2.04 8.35 1.99 8.18 1.99 8C1.99 7.82 2.04 7.65 2.13 7.5C2.22 7.34 2.35 7.22 2.5 7.13L11 2.26C11.3 2.08 11.65 1.99 12 1.99C12.35 1.99 12.7 2.08 13 2.26L21.5 7.13C21.65 7.22 21.78 7.34 21.87 7.5C21.96 7.65 22.01 7.82 22.01 8C22.01 8.18 21.96 8.35 21.87 8.5C21.78 8.66 21.65 8.78 21.5 8.87L13 13.74Z"/>',
  frontend: '<path d="M3 9H21M5 3H19C20.1 3 21 3.9 21 5V19C21 20.1 20.1 21 19 21H5C3.9 21 3 20.1 3 19V5C3 3.9 3.9 3 5 3Z"/>',
  backend: '<path d="M6 6H6.01M6 18H6.01M4 2H20C21.1 2 22 2.9 22 4V8C22 9.1 21.1 10 20 10H4C2.9 10 2 9.1 2 8V4C2 2.9 2.9 2 4 2ZM4 14H20C21.1 14 22 14.9 22 16V20C22 21.1 21.1 22 20 22H4C2.9 22 2 21.1 2 20V16C2 14.9 2.9 14 4 14Z"/>',
  design: '<path d="M12.99 6.74L14.92 10.18M19.14 12C18.21 12.95 17.09 13.7 15.87 14.22C14.64 14.73 13.33 14.99 12 14.99C10.67 14.99 9.36 14.73 8.13 14.22C6.91 13.7 5.8 12.95 4.86 12M21 21L18.84 17.16M3 21L11.02 6.74M14 5C14 6.1 13.1 7 12 7C10.9 7 10 6.1 10 5C10 3.9 10.9 3 12 3C13.1 3 14 3.9 14 5Z"/>',
  behavioral: '<path d="M2.99 16.34C3.14 16.71 3.17 17.12 3.09 17.51L2.02 20.8C1.99 20.97 2 21.14 2.05 21.3C2.1 21.46 2.19 21.61 2.31 21.73C2.44 21.84 2.59 21.93 2.75 21.97C2.92 22.01 3.09 22.01 3.26 21.97L6.67 20.97C7.04 20.9 7.42 20.93 7.77 21.06C9.9 22.06 12.32 22.27 14.6 21.66C16.88 21.04 18.86 19.65 20.21 17.71C21.55 15.78 22.17 13.43 21.96 11.08C21.74 8.74 20.7 6.54 19.03 4.89C17.35 3.23 15.14 2.22 12.79 2.03C10.45 1.84 8.11 2.49 6.19 3.86C4.27 5.23 2.9 7.24 2.31 9.52C1.73 11.8 1.97 14.22 2.99 16.34Z"/>',
  deepdive: '<path d="M14 2H6C5.47 2 4.96 2.21 4.59 2.59C4.21 2.96 4 3.47 4 4V20C4 20.53 4.21 21.04 4.59 21.41C4.96 21.79 5.47 22 6 22H18C18.53 22 19.04 21.79 19.41 21.41C19.79 21.04 20 20.53 20 20V8M14 2C14.32 2 14.63 2.06 14.92 2.18C15.21 2.3 15.48 2.48 15.7 2.71L19.29 6.29C19.52 6.52 19.7 6.78 19.82 7.08C19.94 7.37 20 7.68 20 8M14 2V7C14 7.27 14.11 7.52 14.29 7.71C14.48 7.89 14.73 8 15 8L20 8M10 9H8M16 13H8M16 17H8"/>',
  fundamentals: '<rect x="1.5" y="3.5" width="4.5" height="17" rx="1.5"/><path d="M2.75 7.25H4.75M2.75 16.75H4.75"/><rect x="8" y="3.5" width="4.5" height="17" rx="1.5"/><path d="M9.25 7.25H11.25M9.25 16.75H11.25"/><g transform="rotate(-10 17.96 12)"><rect x="15.71" y="3.5" width="4.5" height="17" rx="1.5"/><path d="M16.96 7.25H18.96M16.96 16.75H18.96"/></g>',
  mic: '<path d="M12 19V22M5 10V12C5 13.86 5.74 15.64 7.05 16.95C8.36 18.26 10.14 19 12 19C13.86 19 15.64 18.26 16.95 16.95C18.26 15.64 19 13.86 19 12V10M12 2C13.66 2 15 3.34 15 5V12C15 13.66 13.66 15 12 15C10.34 15 9 13.66 9 12V5C9 3.34 10.34 2 12 2Z"/>',
  micOff: '<path d="M12 19V22M15 9.34V5C15 4.33 14.77 3.67 14.35 3.15C13.93 2.62 13.34 2.25 12.68 2.1C12.03 1.94 11.34 2.02 10.73 2.3C10.12 2.59 9.62 3.07 9.32 3.67M16.95 16.95C15.97 17.93 14.72 18.6 13.37 18.87C12.01 19.14 10.6 19 9.32 18.47C8.04 17.94 6.95 17.04 6.18 15.89C5.41 14.74 5 13.38 5 12V10M18.89 13.23C18.96 12.82 19 12.41 19 12V10M2 2L22 22M9 9V12C9 12.59 9.18 13.17 9.51 13.67C9.84 14.16 10.3 14.54 10.85 14.77C11.4 15 12 15.06 12.58 14.94C13.17 14.82 13.7 14.54 14.12 14.12"/>',
  // Rune's own glyphs, filled or turned: a solid play and stop, the handset turned to hang up, and
  // corner-down-right mirrored into a hand-it-back arrow.
  play: '<path fill="currentColor" d="M5 5C5 4.65 5.09 4.3 5.27 4C5.45 3.69 5.7 3.44 6 3.27C6.31 3.09 6.65 3 7.01 3C7.36 3 7.7 3.09 8.01 3.27L20 10.27C20.31 10.45 20.56 10.7 20.73 11C20.91 11.3 21 11.65 21 12C21 12.35 20.91 12.69 20.74 13C20.56 13.3 20.31 13.55 20.01 13.73L8.01 20.73C7.7 20.91 7.36 21 7.01 21C6.65 21 6.31 20.91 6 20.73C5.7 20.56 5.45 20.31 5.27 20C5.09 19.7 5 19.35 5 19V5Z"/>',
  stop: '<path fill="currentColor" transform="matrix(.62 0 0 .62 4.56 4.56)" d="M19 3H5C3.9 3 3 3.9 3 5V19C3 20.1 3.9 21 5 21H19C20.1 21 21 20.1 21 19V5C21 3.9 20.1 3 19 3Z"/>',
  // Not in Rune yet (maximize, minimize, headphones, audio waveform): drawn on its grid, edges 2 to 3 units in.
  expand: '<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
  shrink: '<path d="M14 4v6h6M10 20v-6H4M14 10l7-7M10 14l-7 7"/>',
  handover: '<g transform="matrix(-1 0 0 1 24 0)"><path d="M15 20L20 15L15 10M20 15H8C6.94 15 5.92 14.58 5.17 13.83C4.42 13.08 4 12.06 4 11V4"/></g>',
  end: '<g transform="rotate(135 12 12)"><path d="M13.83 16.57C14.04 16.66 14.27 16.68 14.49 16.63C14.71 16.57 14.91 16.45 15.04 16.27L15.4 15.8C15.59 15.55 15.83 15.35 16.11 15.21C16.38 15.07 16.69 15 17 15H20C20.53 15 21.04 15.21 21.41 15.59C21.79 15.96 22 16.47 22 17V20C22 20.53 21.79 21.04 21.41 21.41C21.04 21.79 20.53 22 20 22C15.23 22 10.65 20.1 7.27 16.73C3.9 13.35 2 8.77 2 4C2 3.47 2.21 2.96 2.59 2.59C2.96 2.21 3.47 2 4 2H7C7.53 2 8.04 2.21 8.41 2.59C8.79 2.96 9 3.47 9 4V7C9 7.31 8.93 7.62 8.79 7.89C8.65 8.17 8.45 8.41 8.2 8.6L7.73 8.95C7.55 9.09 7.42 9.29 7.37 9.52C7.31 9.74 7.34 9.98 7.44 10.18C8.81 12.96 11.05 15.2 13.83 16.57Z"/></g>',
  chevronDown: '<path d="M6 9L12 15L18 9"/>',
  check: '<path d="M20 6L9 17L4 12"/>',
  x: '<path d="M18 6L6 18M6 6L18 18"/>',
  warn: '<path d="M12 9V13M12 17H12.01M21.73 18L13.73 4C13.56 3.69 13.3 3.44 13 3.26C12.69 3.08 12.34 2.99 11.99 2.99C11.64 2.99 11.29 3.08 10.98 3.26C10.68 3.44 10.42 3.69 10.25 4L2.25 18C2.07 18.31 1.98 18.65 1.98 19C1.98 19.36 2.08 19.7 2.25 20.01C2.43 20.31 2.69 20.56 2.99 20.74C3.3 20.91 3.65 21 4 21H20C20.35 21 20.7 20.91 21 20.73C21.3 20.56 21.56 20.3 21.73 20C21.91 19.7 22 19.35 22 19C22 18.65 21.91 18.3 21.73 18Z"/>',
  speaker: '<path d="M16 9C16.65 9.87 17 10.92 17 12C17 13.08 16.65 14.13 16 15M19.36 18.36C20.2 17.53 20.86 16.54 21.32 15.44C21.77 14.35 22 13.18 22 12C22 10.82 21.77 9.65 21.32 8.56C20.86 7.46 20.2 6.47 19.36 5.64M11 4.7C11 4.56 10.96 4.43 10.88 4.31C10.8 4.2 10.69 4.1 10.56 4.05C10.44 4 10.29 3.98 10.16 4.01C10.02 4.04 9.9 4.11 9.8 4.2L6.41 7.59C6.28 7.72 6.13 7.82 5.96 7.89C5.78 7.96 5.6 8 5.42 8H3C2.73 8 2.48 8.11 2.29 8.29C2.11 8.48 2 8.73 2 9V15C2 15.27 2.11 15.52 2.29 15.71C2.48 15.89 2.73 16 3 16H5.42C5.6 16 5.78 16.04 5.96 16.11C6.13 16.18 6.28 16.28 6.41 16.41L9.8 19.8C9.89 19.9 10.02 19.96 10.16 19.99C10.29 20.02 10.44 20 10.56 19.95C10.69 19.9 10.8 19.81 10.88 19.69C10.96 19.57 11 19.44 11 19.3V4.7Z"/>',
  waveform: '<path d="M2 10v4M6 6v12M10 3v18M14 8v8M18 5v14M22 10v4"/>',
  run: '<path d="M5 5C5 4.65 5.09 4.3 5.27 4C5.45 3.69 5.7 3.44 6 3.27C6.31 3.09 6.65 3 7.01 3C7.36 3 7.7 3.09 8.01 3.27L20 10.27C20.31 10.45 20.56 10.7 20.73 11C20.91 11.3 21 11.65 21 12C21 12.35 20.91 12.69 20.74 13C20.56 13.3 20.31 13.55 20.01 13.73L8.01 20.73C7.7 20.91 7.36 21 7.01 21C6.65 21 6.31 20.91 6 20.73C5.7 20.56 5.45 20.31 5.27 20C5.09 19.7 5 19.35 5 19V5Z"/>',
  sparkle: '<path d="M20 2V6M22 4H18M11.02 2.81C11.06 2.58 11.18 2.38 11.36 2.23C11.54 2.08 11.77 2 12 2C12.23 2 12.46 2.08 12.64 2.23C12.82 2.38 12.94 2.58 12.98 2.81L14.03 8.37C14.11 8.77 14.3 9.13 14.59 9.41C14.87 9.7 15.23 9.89 15.63 9.97L21.19 11.02C21.42 11.06 21.62 11.18 21.77 11.36C21.92 11.54 22 11.77 22 12C22 12.23 21.92 12.46 21.77 12.64C21.62 12.82 21.42 12.94 21.19 12.98L15.63 14.03C15.23 14.11 14.87 14.3 14.59 14.59C14.3 14.87 14.11 15.23 14.03 15.63L12.98 21.19C12.94 21.42 12.82 21.62 12.64 21.77C12.46 21.92 12.23 22 12 22C11.77 22 11.54 21.92 11.36 21.77C11.18 21.62 11.06 21.42 11.02 21.19L9.97 15.63C9.89 15.23 9.7 14.87 9.41 14.59C9.13 14.3 8.77 14.11 8.37 14.03L2.81 12.98C2.58 12.94 2.38 12.82 2.23 12.64C2.08 12.46 2 12.23 2 12C2 11.77 2.08 11.54 2.23 11.36C2.38 11.18 2.58 11.06 2.81 11.02L8.37 9.97C8.77 9.89 9.13 9.7 9.41 9.41C9.7 9.13 9.89 8.77 9.97 8.37L11.02 2.81ZM6 20C6 21.1 5.1 22 4 22C2.9 22 2 21.1 2 20C2 18.9 2.9 18 4 18C5.1 18 6 18.9 6 20Z"/>',
  back: '<path d="M15 18L9 12L15 6"/>',
  chart: '<path d="M3 3V19C3 19.53 3.21 20.04 3.59 20.41C3.96 20.79 4.47 21 5 21H21M7 16H15M7 11H19M7 6H10"/>',
  search: '<path d="M21 21L16.66 16.66M19 11C19 15.42 15.42 19 11 19C6.58 19 3 15.42 3 11C3 6.58 6.58 3 11 3C15.42 3 19 6.58 19 11Z"/>',
  arrowRight: '<path d="M5 12H19M12 19L19 12L12 5"/>',
  minus: '<path d="M5 12H19"/>',
  plus: '<path d="M5 12H19M12 5V19"/>',
  headphones: '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
  copy: '<path d="M4 16C2.9 16 2 15.1 2 14V4C2 2.9 2.9 2 4 2H14C15.1 2 16 2.9 16 4M10 8H20C21.1 8 22 8.9 22 10V20C22 21.1 21.1 22 20 22H10C8.9 22 8 21.1 8 20V10C8 8.9 8.9 8 10 8Z"/>',
  external: '<path d="M21 13V19C21 19.53 20.79 20.04 20.41 20.41C20.04 20.79 19.53 21 19 21H5C4.47 21 3.96 20.79 3.59 20.41C3.21 20.04 3 19.53 3 19V5C3 4.47 3.21 3.96 3.59 3.59C3.96 3.21 4.47 3 5 3H11M21 3L12 12M21 9V3H15"/>',
  undo: '<path d="M3 12C3 13.78 3.53 15.52 4.52 17C5.51 18.48 6.91 19.63 8.56 20.31C10.2 21 12.01 21.17 13.76 20.83C15.5 20.48 17.11 19.62 18.36 18.36C19.62 17.11 20.48 15.5 20.83 13.76C21.17 12.01 21 10.2 20.31 8.56C19.63 6.91 18.48 5.51 17 4.52C15.52 3.53 13.78 3 12 3C9.48 3.01 7.07 3.99 5.26 5.74L3 8M8 8H3V3"/>',
  book: '<path d="M10 2V10L13 7L16 10V2"/><path d="M4 19.5V4.5C4 3.12 5.12 2 6.5 2H19V22H6.5C5.12 22 4 20.88 4 19.5ZM4 19.5C4 18.12 5.12 17 6.5 17H19"/>',
  history: '<path d="M3 12C3 13.78 3.53 15.52 4.52 17C5.51 18.48 6.91 19.63 8.56 20.31C10.2 21 12.01 21.17 13.76 20.83C15.5 20.48 17.11 19.62 18.36 18.36C19.62 17.11 20.48 15.5 20.83 13.76C21.17 12.01 21 10.2 20.31 8.56C19.63 6.91 18.48 5.51 17 4.52C15.52 3.53 13.78 3 12 3C9.48 3.01 7.07 3.99 5.26 5.74L3 8M8 8H3V3M12 7V12L16 14"/>',
  eyeOff: '<path d="M10.73 5.08C13.06 4.8 15.42 5.29 17.44 6.48C19.47 7.67 21.04 9.48 21.94 11.65C22.02 11.88 22.02 12.12 21.94 12.35C21.57 13.24 21.08 14.08 20.49 14.84M14.08 14.16C13.52 14.7 12.76 15.01 11.97 15C11.19 14.99 10.43 14.68 9.88 14.12C9.32 13.57 9.01 12.81 9 12.03C8.99 11.24 9.3 10.48 9.84 9.92M17.48 17.5C16.15 18.28 14.67 18.78 13.14 18.94C11.61 19.1 10.06 18.93 8.59 18.45C7.13 17.96 5.79 17.16 4.66 16.11C3.54 15.06 2.65 13.77 2.06 12.35C1.98 12.12 1.98 11.88 2.06 11.65C2.95 9.5 4.51 7.7 6.51 6.51M2 2L22 22"/>',
};

function icon(name, cls = "") {
  return `<svg class="sym${cls ? " " + cls : ""}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;
}
// Static markup asks for a symbol with <span data-icon="mic"></span>.
function hydrateIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((el) => { el.innerHTML = icon(el.dataset.icon); el.classList.add("sym-wrap"); });
}

// Shortcut keycaps, spelled the way this machine's keyboard is labeled.
const IS_MAC = /Mac|iPhone|iPad/.test(navigator.platform);
const KEY_LABELS = IS_MAC ? { ctrl: "⌃", shift: "⇧", enter: "↩" } : { ctrl: "Ctrl", shift: "Shift", enter: "Enter" };
function keycaps(spec) { return spec.split(" ").map((k) => `<kbd>${KEY_LABELS[k] || k}</kbd>`).join(""); }
function hydrateKeys(root = document) {
  root.querySelectorAll("[data-keys]").forEach((el) => { el.innerHTML = keycaps(el.dataset.keys); el.classList.add("keys"); });
}

// A row of bars that follow an audio level (0 to 1). They rise fast and fall slowly, as a level meter should, so
// speech reads as a lively shape instead of a flicker. Only transform changes, so it stays off the layout path.
class LevelBars {
  constructor(el, count = 5) {
    el.innerHTML = "<i></i>".repeat(count);
    this.bars = [...el.children];
    this.value = 0;
    // A centered hump, so a single level still looks like a voice rather than a block.
    this.shape = this.bars.map((_, i) => 0.55 + 0.45 * Math.sin(Math.PI * (i + 0.5) / count));
  }
  set(level) {
    const target = Math.max(0, Math.min(1, level));
    this.value += (target - this.value) * (target > this.value ? 0.55 : 0.12);
    const t = performance.now() / 1000;
    this.bars.forEach((b, i) => {
      const wobble = 0.72 + 0.28 * Math.sin(t * 11 + i * 1.9);
      const s = 0.16 + 0.84 * Math.min(1, this.value * this.shape[i] * wobble * 1.5);
      b.style.transform = `scaleY(${s.toFixed(3)})`;
    });
  }
}

// A segmented control in front of a <select>. The select stays the source of truth, because app.js and the URL
// presets read and set .value; call the returned refresh() after setting .value from code.
function segmented(select, label) {
  const wrap = document.createElement("div");
  wrap.className = "segmented";
  wrap.setAttribute("role", "radiogroup");
  wrap.setAttribute("aria-label", label);
  const buttons = [...select.options].map((o) => {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("role", "radio"); b.textContent = o.dataset.short || o.textContent;
    b.onclick = () => { if (select.value !== o.value) { select.value = o.value; select.dispatchEvent(new Event("change")); } refresh(); };
    wrap.appendChild(b);
    return b;
  });
  const thumb = document.createElement("span"); thumb.className = "segmented-thumb"; wrap.prepend(thumb);
  wrap.style.setProperty("--n", buttons.length);
  // Arrow keys move the selection, as in any radio group; only the selected segment is a tab stop.
  wrap.addEventListener("keydown", (e) => {
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!d) return;
    e.preventDefault();
    const i = (select.selectedIndex + d + buttons.length) % buttons.length;
    buttons[i].click(); buttons[i].focus();
  });
  function refresh() {
    // A stale stored value or a bad URL preset leaves no option selected; select the first, so what the segments
    // show is what the select holds.
    if (select.selectedIndex < 0) select.selectedIndex = 0;
    const i = select.selectedIndex;
    wrap.style.setProperty("--i", i);
    buttons.forEach((b, j) => { b.setAttribute("aria-checked", String(i === j)); b.tabIndex = i === j ? 0 : -1; });
  }
  select.hidden = true;
  select.after(wrap);
  select.addEventListener("change", refresh);
  refresh();
  return refresh;
}

// The one alert the room uses: confirming the end of an interview. Resolves true when the confirm button is chosen;
// Escape and Cancel resolve false. The confirm button is the default, so Return accepts.
function confirmAlert({ title, text, confirm, cancel = "Cancel", tone = "" }) {
  const d = document.getElementById("alert");
  d.querySelector(".alert-title").textContent = title;
  d.querySelector(".alert-text").textContent = text;
  d.querySelector("[value=confirm]").textContent = confirm;
  d.querySelector("[value=confirm]").className = "pill " + (tone === "danger" ? "pill-rose" : "pill-white");
  d.querySelector("[value=cancel]").textContent = cancel;
  d.returnValue = "";
  d.showModal();
  d.querySelector("[value=confirm]").focus();
  return new Promise((resolve) => d.addEventListener("close", () => resolve(d.returnValue === "confirm"), { once: true }));
}

// Notices for things that went wrong mid-round. A failure must be visible in every round (in a voice round it would
// otherwise just sound like silence), but it must not block the call, so these never take focus. An error stays
// until the user dismisses it (the user may be mid-sentence when it arrives); other notices leave on their own, and hovering
// pauses that. The same message again doesn't stack a copy.
function notify(message, { tone = "error", timeout = tone === "error" ? 0 : 12000 } = {}) {
  // The room's own notices live inside the room, which is hidden everywhere else: there, the app's.
  const room = document.getElementById("room");
  const host = document.getElementById(room && !room.hidden ? "notices" : "app-notices") || document.getElementById("notices");
  if (!host) return;
  let n = [...host.children].find((c) => c.dataset.message === message && !c.classList.contains("leaving"));
  if (!n) {
    n = document.createElement("div");
    n.className = "notice"; n.dataset.tone = tone; n.dataset.message = message; n.setAttribute("role", "alert");
    n.innerHTML = `${icon(tone === "error" ? "warn" : "sparkle", "notice-icon")}<p></p><button class="notice-close" aria-label="Dismiss">${icon("x")}</button>`;
    n.querySelector("p").textContent = message;
    const close = () => { clearTimeout(n.timer); n.classList.add("leaving"); setTimeout(() => n.remove(), 180); };
    n.querySelector("button").onclick = close;
    n.close = close;
    if (timeout) {
      n.addEventListener("mouseenter", () => clearTimeout(n.timer));
      n.addEventListener("mouseleave", () => { n.timer = setTimeout(close, 4000); });
    }
    host.prepend(n);
    while (host.children.length > 3) host.lastChild.remove();
  }
  clearTimeout(n.timer);
  if (timeout) n.timer = setTimeout(n.close, timeout);
}

// A grip that sets an element's maximum height by dragging (the problem pad above the editor), kept per round type.
// Double-click returns it to the stylesheet's default.
function dragHeight(grip, target, key) {
  const storeKey = "mockroom.height." + key;
  const apply = (px) => { target.style.maxHeight = px ? Math.round(Math.min(innerHeight * 0.75, Math.max(72, px))) + "px" : ""; };
  try { apply(+localStorage.getItem(storeKey) || 0); } catch (_) {}
  grip.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    grip.setPointerCapture(e.pointerId);
    document.body.classList.add("resizing-rows");
    const startY = e.clientY, startH = target.getBoundingClientRect().height;
    const move = (ev) => apply(startH + ev.clientY - startY);
    const up = () => {
      grip.removeEventListener("pointermove", move);
      document.body.classList.remove("resizing-rows");
      try { localStorage.setItem(storeKey, String(parseFloat(target.style.maxHeight) || 0)); } catch (_) {}
    };
    grip.addEventListener("pointermove", move);
    grip.addEventListener("pointerup", up, { once: true });
    grip.addEventListener("pointercancel", up, { once: true });
  });
  grip.addEventListener("dblclick", () => { apply(0); try { localStorage.removeItem(storeKey); } catch (_) {} });
}

// A draggable divider between two panes. The left pane's share is kept per round type, so the room opens the way the user
// left it. Iframes (the preview, the whiteboard) would swallow the pointer mid-drag, so they ignore it while dragging.
function splitView(layout, divider, key) {
  const MIN = 0.32, MAX = 0.78, DEFAULT = 0.62;
  const storeKey = "mockroom.split." + key;
  let share = DEFAULT;
  try { share = +localStorage.getItem(storeKey) || DEFAULT; } catch (_) {}
  const apply = (v) => {
    share = Math.min(MAX, Math.max(MIN, v));
    layout.style.setProperty("--split", (share * 100).toFixed(2) + "%");
    divider.setAttribute("aria-valuenow", Math.round(share * 100));
  };
  const save = () => { try { localStorage.setItem(storeKey, String(share)); } catch (_) {} };
  apply(share);
  divider.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    divider.setPointerCapture(e.pointerId);
    document.body.classList.add("resizing");
    const box = layout.getBoundingClientRect();
    // Keep the grab offset, so the divider doesn't jump to the pointer's exact x on the first move.
    const grab = e.clientX - divider.getBoundingClientRect().left - divider.offsetWidth / 2;
    const move = (ev) => apply((ev.clientX - grab - box.left) / box.width);
    const up = () => {
      divider.removeEventListener("pointermove", move);
      document.body.classList.remove("resizing");
      save();
    };
    divider.addEventListener("pointermove", move);
    divider.addEventListener("pointerup", up, { once: true });
    divider.addEventListener("pointercancel", up, { once: true });
  });
  divider.addEventListener("dblclick", () => { apply(DEFAULT); save(); });
  divider.addEventListener("keydown", (e) => {
    const d = { ArrowLeft: -0.02, ArrowRight: 0.02 }[e.key];
    if (d) { e.preventDefault(); apply(share + d); save(); }
  });
}

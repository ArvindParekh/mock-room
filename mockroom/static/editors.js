// The two editors a coding round can use. Both expose the same small interface to the room:
//   value          the latest code the room knows about
//   onChange(fn)   called when the code changes
//   onKey(fn)      called on any keystroke (typing counts as working, even in normal mode)
//   focus()
//
// NvimEditor is the user's own Neovim (their config, keymaps, LSP; Copilot off), running on the server in a pseudo-terminal
// and drawn here by xterm.js. CoderpadEditor is Monaco with Vim keybindings, autocomplete and auto-closing
// brackets, which is what CoderPad gives them on a real round.

// Integrity hashes for the CDN files this page runs with its token in reach, so a tampered copy is refused.
// (Monaco's own sub-modules and Excalidraw's lazy chunks are fetched by their loaders and can't be pinned this way.)
const SRI = {
  "https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/lib/xterm.js": "sha384-M169f14mRZOXm3hD/v2Ti0ThIT/RnAQagXA9nlE15yHAtrW19gdePJh/HaTzUOe/",
  "https://cdn.jsdelivr.net/npm/@xterm/addon-fit@0.10.0/lib/addon-fit.js": "sha384-iF+jqbuti4XlB64clWgFWYEscb+UnSRv3VgVikGYZu+otNFnSHr7y7NcKfBnGizn",
  "https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/css/xterm.css": "sha384-8Xk9wy/gzEDUKrXtrmCFa2bBuK3BpjpDuL/p0SeKQX19Khl/M+lHOgD/CyYf7efP",
  "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.52.2/min/vs/loader.min.js": "sha384-UcP5/iVWyRzIhnVjcB2o9W1eoYKL5fAhHTRzvFZg8ctOsoAoDeBQyQuyIk+BJ/nh",
  "https://cdnjs.cloudflare.com/ajax/libs/react/18.3.1/umd/react.production.min.js": "sha384-DGyLxAyjq0f9SPpVevD6IgztCFlnMF6oW/XQGmfe+IsZ8TqEiDrcHkMLKI6fiB/Z",
  "https://cdnjs.cloudflare.com/ajax/libs/react-dom/18.3.1/umd/react-dom.production.min.js": "sha384-gTGxhz21lVGYNMcdJOyq01Edg0jhn/c22nsx0kyqP0TxaV5WVdsSH1fSDUf5YJj1",
  "https://unpkg.com/@excalidraw/excalidraw@0.17.6/dist/excalidraw.production.min.js": "sha384-2RnaDBiRrWXqT5k4HtP4X4gh/ukRFg9zn1Sjt+JeYQOUWSYYnN1tKE4FL9QA3Wdl",
};
function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script"); s.src = src; s.onload = resolve;
    if (SRI[src]) { s.integrity = SRI[src]; s.crossOrigin = "anonymous"; }
    s.onerror = () => reject(new Error("could not load " + src)); document.head.appendChild(s);
  });
}
// A UMD library (xterm, React, Excalidraw) loaded while Monaco's AMD loader is on the page (it is, once practice or
// a CoderPad-style round has opened an editor) registers itself as an AMD module and never sets the global the room
// reads. With `define` hidden while it loads, it takes the global path, as on a fresh page.
async function loadGlobalScript(src) {
  const amd = window.define && window.define.amd ? window.define : null;
  if (amd) window.define = undefined;
  try { await loadScript(src); } finally { if (amd) window.define = amd; }
}
function loadCss(href) {
  const l = document.createElement("link"); l.rel = "stylesheet"; l.href = href;
  if (SRI[href]) { l.integrity = SRI[href]; l.crossOrigin = "anonymous"; }
  document.head.appendChild(l);
}

class NvimEditor {
  constructor(el, sid, hotkeys) {
    this.el = el; this.sid = sid; this.hotkeys = hotkeys; this.value = ""; this.changeFns = []; this.keyFns = [];
    this.inputBuf = ""; this.sending = false; this.from = 0;
  }
  onChange(fn) { this.changeFns.push(fn); }
  onKey(fn) { this.keyFns.push(fn); }
  async mount() {
    loadCss("https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/css/xterm.css");
    await loadGlobalScript("https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/lib/xterm.js");
    await loadGlobalScript("https://cdn.jsdelivr.net/npm/@xterm/addon-fit@0.10.0/lib/addon-fit.js");
    const term = new Terminal({
      // A Nerd Font if one is installed, so the config's icons render. Falls back to any monospace font.
      fontFamily: '"GeistMono Nerd Font Mono", "GeistMono NFM", "Symbols Nerd Font Mono", ui-monospace, monospace',
      fontSize: 15, cursorBlink: true, allowProposedApi: true, scrollback: 0,
      theme: { background: "#09090d" },
    });
    const fit = new FitAddon.FitAddon(); term.loadAddon(fit);
    term.open(this.el); fit.fit();
    this.term = term; this.fit = fit;
    // The room's own shortcuts must work inside Neovim too; everything else goes to nvim untouched.
    term.attachCustomKeyEventHandler((e) => {
      if (e.type === "keydown" && e.ctrlKey && e.key === "Enter") { e.preventDefault(); this.hotkeys(e.shiftKey ? "run" : "handoff"); return false; }
      return true;
    });
    term.onData((d) => { this.keyFns.forEach((f) => f()); this.send(d); });
    term.onBinary((d) => this.send(d));
    this.startedAt = Date.now();
    const r = await post("/api/term/start", { sid: this.sid, cols: term.cols, rows: term.rows });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Neovim did not start");
    // Ended while Neovim was starting: destroy() has run, so start nothing that would outlive the round.
    if (this.stopped) return;
    this.stream();
    this.resizer = new ResizeObserver(() => {
      if (this.stopped) return;
      fit.fit();
      clearTimeout(this.resizeTimer);
      this.resizeTimer = setTimeout(() => post("/api/term/resize", { sid: this.sid, cols: term.cols, rows: term.rows }), 120);
    });
    this.resizer.observe(this.el);
    // Neovim saves as the user types; the room picks the file up from the server.
    this.poll = setInterval(() => this.refresh(), 700);
    term.focus();
  }
  // Keystrokes go one request at a time: two requests in flight can reach nvim in either order (separate
  // connections, separate server threads), which would scramble fast typing or a "jk" escape. Whatever is typed
  // while one is in flight goes in the next.
  send(d) {
    this.inputBuf += d;
    if (!this.sending) this.flushInput();
  }
  async flushInput() {
    this.sending = true;
    while (this.inputBuf && !this.stopped) {
      const data = this.inputBuf; this.inputBuf = "";
      try { await post("/api/term/input", { sid: this.sid, data }); } catch (_) { /* nvim restarting; drop */ }
    }
    this.sending = false;
  }
  async stream() {
    try {
      const r = await post("/api/term/stream", { sid: this.sid, from: this.from });
      const reader = r.body.getReader(); const dec = new TextDecoder(); let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let i;
        while ((i = buf.indexOf("\n\n")) >= 0) {
          const line = buf.slice(0, i); buf = buf.slice(i + 2);
          if (!line.startsWith("data: ")) continue;
          const ev = JSON.parse(line.slice(6));
          if (ev.exit) {
            // A :wq reflex shouldn't end their editor for the round: reopen Neovim on the same (saved) file. If it
            // keeps dying right after starting (a broken config), stop trying instead of forking in a loop.
            if (this.stopped) return;
            const now = Date.now();
            this.quickExits = now - (this.startedAt || 0) < 5000 ? (this.quickExits || 0) + 1 : 0;
            if (this.quickExits >= 2) { this.term.write("\r\n[Neovim keeps exiting on start. Reload the page, or use the CoderPad-style editor.]\r\n"); return; }
            this.startedAt = now;
            this.term.write("\r\n[Neovim exited. Reopening it; your code is saved.]\r\n");
            const r2 = await post("/api/term/start", { sid: this.sid, cols: this.term.cols, rows: this.term.rows }).catch(() => null);
            if (!r2 || !r2.ok) { this.term.write("[Couldn't reopen Neovim. Reload the page.]\r\n"); return; }
            this.from = 0; this.term.reset(); this.sampled = false;
            break;
          }
          this.term.write(Uint8Array.from(atob(ev.out), (c) => c.charCodeAt(0)));
          this.from = ev.i;
          if (!this.sampled) { this.sampled = true; setTimeout(() => this.matchBackground(), 1500); }
        }
      }
    } catch (_) { /* network blip: reconnect below */ }
    if (!this.stopped) setTimeout(() => this.stream(), 500);
  }
  async refresh() {
    const r = await post("/api/code", { sid: this.sid }).catch(() => null);
    if (!r || !r.ok) return;
    const { code, files } = await r.json();
    // A back-end round has more than one file (server.ts, App.tsx); any of them changing is a change.
    const key = files ? JSON.stringify(files) : code;
    if (key !== this.key) { this.key = key; this.value = code; this.files = files || null; this.changeFns.forEach((f) => f(code)); }
  }
  // Neovim paints every cell itself, but the strip left over when the window isn't a whole number of cells shows
  // the terminal's own background. Take that from what Neovim painted (the most common background among a few
  // cells), so the window is one surface whatever colorscheme the user runs, and the header reads on it.
  matchBackground() {
    if (this.stopped || !this.term) return;
    const buf = this.term.buffer.active, counts = {};
    for (const [fx, fy] of [[0.5, 0.3], [0.8, 0.5], [0.6, 0.7], [0.9, 0.2], [0.4, 0.55]]) {
      const cell = buf.getLine(Math.floor(this.term.rows * fy))?.getCell(Math.floor(this.term.cols * fx));
      if (cell && cell.isBgRGB()) { const c = cell.getBgColor(); counts[c] = (counts[c] || 0) + 1; }
    }
    const best = Object.entries(counts).sort((a, b) => b[1] - a[1])[0];
    if (!best) return;
    const rgb = +best[0], hex = "#" + rgb.toString(16).padStart(6, "0");
    const [r, g, b] = [rgb >> 16, (rgb >> 8) & 255, rgb & 255].map((v) => v / 255);
    this.term.options.theme = { ...this.term.options.theme, background: hex };
    const win = this.el.closest(".window");
    win.style.setProperty("--editor-bg", hex);
    win.dataset.tone = 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.5 ? "light" : "dark";
  }
  focus() { this.term && this.term.focus(); }
  destroy() { this.stopped = true; clearInterval(this.poll); this.resizer && this.resizer.disconnect(); }
}

class CoderpadEditor {
  // lang: "python", "jsx" or "ts". files: {name: text} for a round with several files (a back-end round's server.ts
  // and App.tsx), shown as tabs; `value` is always the first file, and `files` all of them.
  constructor(el, lang, starter, hotkeys, files = null) {
    this.el = el; this.lang = lang; this.value = starter; this.hotkeys = hotkeys; this.changeFns = []; this.keyFns = [];
    this.fileTexts = files;
  }
  get files() { return this.models ? Object.fromEntries(Object.entries(this.models).map(([n, m]) => [n, m.getValue()])) : null; }
  onChange(fn) { this.changeFns.push(fn); }
  onKey(fn) { this.keyFns.push(fn); }
  async mount() {
    const base = "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.52.2/min";
    // Practice can open an editor more than once in a page; the loader may only run once.
    if (!window.require || !window.require.config) {
      await loadScript(base + "/vs/loader.min.js");
      window.require.config({ paths: { vs: base + "/vs", "monaco-vim": "https://cdn.jsdelivr.net/npm/monaco-vim@0.4.2/dist/monaco-vim" } });
    }
    const MonacoVim = await new Promise((resolve, reject) =>
      window.require(["vs/editor/editor.main"], () => window.require(["monaco-vim"], resolve, reject), reject));
    const jsx = this.lang === "jsx" || this.lang === "ts";  // anything TypeScript-shaped
    if (jsx) {
      // TSX, so JSX parses and React types give real autocomplete-like hints without a type checker nagging.
      monaco.languages.typescript.typescriptDefaults.setCompilerOptions({ jsx: monaco.languages.typescript.JsxEmit.React,
        target: monaco.languages.typescript.ScriptTarget.ES2020, allowNonTsExtensions: true });
      monaco.languages.typescript.typescriptDefaults.setDiagnosticsOptions({ noSemanticValidation: true });
    }
    // A page can open editors more than once (practice); a model left behind under the same name would collide.
    const fresh = (text, lang, name) => {
      const uri = monaco.Uri.parse("file:///" + name);
      monaco.editor.getModel(uri)?.dispose();
      return monaco.editor.createModel(text, lang, uri);
    };
    let model;
    if (this.fileTexts) {
      this.models = {};
      for (const [name, text] of Object.entries(this.fileTexts)) this.models[name] = fresh(text, "typescript", name);
      model = Object.values(this.models)[0];
    } else {
      model = fresh(this.value, jsx ? "typescript" : "python", this.lang === "ts" ? "server.ts" : jsx ? "App.tsx" : "solution.py");
    }
    // The room's own surfaces, in both appearances, so the editor reads as part of the window it sits in.
    monaco.editor.defineTheme("room-dark", { base: "vs-dark", inherit: true, rules: [], colors: {
      "editor.background": "#09090d", "editorGutter.background": "#09090d", "editor.lineHighlightBackground": "#ffffff08",
      "editor.lineHighlightBorder": "#00000000", "editorLineNumber.foreground": "#6e6e73",
      "editorLineNumber.activeForeground": "#a1a1a6", "editor.selectionBackground": "#6f8dff40",
      "editorCursor.foreground": "#f5f5f7", "editorWidget.background": "#15151c", "editorWidget.border": "#ffffff1f",
      "editorSuggestWidget.background": "#15151c", "editorSuggestWidget.selectedBackground": "#6f8dff33",
      "scrollbarSlider.background": "#ffffff18", "scrollbarSlider.hoverBackground": "#ffffff28" } });
    monaco.editor.defineTheme("room-light", { base: "vs", inherit: true, rules: [], colors: {
      "editor.background": "#ffffff", "editor.lineHighlightBackground": "#0000000a", "editor.lineHighlightBorder": "#00000000",
      "editorLineNumber.foreground": "#8e8e93", "editorLineNumber.activeForeground": "#1d1d1f",
      "editor.selectionBackground": "#0071e330", "editorWidget.background": "#ffffff", "editorWidget.border": "#0000001a",
      "editorSuggestWidget.selectedBackground": "#0071e322", "scrollbarSlider.background": "#0000001a" } });
    const dark = matchMedia("(prefers-color-scheme: dark)");
    const theme = () => "room-dark";  // the room is dark in every appearance
    this.ed = monaco.editor.create(this.el, {
      model, theme: theme(), fontSize: 14, lineHeight: 22, minimap: { enabled: false }, automaticLayout: true,
      autoClosingBrackets: "always", autoClosingQuotes: "always", tabSize: jsx ? 2 : 4, insertSpaces: true,
      scrollBeyondLastLine: false, fontFamily: '"GeistMono Nerd Font Mono", "Geist Mono", ui-monospace, monospace',
      padding: { top: 12, bottom: 12 }, lineNumbersMinChars: 3, renderLineHighlight: "line",
      overviewRulerBorder: false, hideCursorInOverviewRuler: true, scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10 },
    });
    dark.addEventListener("change", () => monaco.editor.setTheme(theme()));
    const status = document.createElement("div"); status.className = "vim-status"; this.el.after(status);
    this.vim = MonacoVim.initVimMode(this.ed, status);
    this.ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => this.hotkeys("handoff"));
    this.ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => this.hotkeys("run"));
    this.ed.onKeyDown(() => this.keyFns.forEach((f) => f()));
    const first = model;
    for (const m of this.models ? Object.values(this.models) : [model]) {
      m.onDidChangeContent(() => { this.value = first.getValue(); this.changeFns.forEach((f) => f(this.value)); });
    }
    if (this.models && Object.keys(this.models).length > 1) this.tabStrip();  // one file needs no tabs
    this.ed.focus();
  }
  // Tabs above the editor, one per file; each keeps its own cursor and scroll.
  tabStrip() {
    const strip = document.createElement("div");
    strip.className = "file-tabs"; strip.setAttribute("role", "tablist");
    const views = {};
    let current = Object.keys(this.models)[0];
    for (const name of Object.keys(this.models)) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "file-tab"; b.textContent = name; b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(name === current));
      b.onclick = () => {
        if (name === current) return;
        views[current] = this.ed.saveViewState();
        current = name;
        this.ed.setModel(this.models[name]);
        if (views[name]) this.ed.restoreViewState(views[name]);
        strip.querySelectorAll(".file-tab").forEach((t) => t.setAttribute("aria-selected", String(t.textContent === name)));
        this.ed.focus();
      };
      strip.appendChild(b);
    }
    this.el.before(strip);
    this.strip = strip;
  }
  focus() { this.ed && this.ed.focus(); }
  destroy() {}
}

// A back-end round's server, from the page: the Requests panel (their curl or Postman), the server's log, its status,
// and the bridge that lets a full-stack preview's fetch() reach it. The server itself runs on the room's machine
// (mockroom/backend.py); everything here goes through the room's /api/backend/* routes, so the interviewer sees it.
//
// One ServerPanel serves a live round (by sid), a practice run or a review's "Run it" (by key). It loads before
// app.js and uses its helpers ($, post, escHtml, icon, ...) only when it runs.

const SERVER_STATUS = {
  running: ["ok", "Running"], starting: ["busy", "Starting"], crashed: ["error", "Crashed"],
  not_listening: ["warn", "Not listening"], stopped: ["idle", "Not started"],
};
const METHODS_WITH_BODY = new Set(["POST", "PUT", "PATCH", "DELETE"]);

// Several files in one string, for an answer key or a review: "// ===== App.tsx =====" starts each one after the first.
function splitFiles(code, first = "server.ts") {
  const out = {}; let name = first, buf = [];
  for (const line of String(code || "").split("\n")) {
    const m = line.match(/^\/\/ ===== ([\w.-]+) =====$/);
    if (m) { if (buf.join("\n").trim()) out[name] = buf.join("\n").replace(/\s+$/, "") + "\n"; name = m[1]; buf = []; continue; }
    buf.push(line);
  }
  if (buf.join("\n").trim() || !Object.keys(out).length) out[name] = buf.join("\n").replace(/\s+$/, "") + "\n";
  return out;
}

function joinFiles(files) {
  return Object.entries(files).map(([name, text], i) => (i ? `// ===== ${name} =====\n` : "") + String(text).replace(/\s+$/, "")).join("\n\n") + "\n";
}

class ServerPanel {
  // where: { sid } or { key }. files(): the editor's files now, or null when the server reads them itself (Neovim).
  constructor({ requestsEl, logEl, statusEl, restartEl, where, files = () => null, onActivity = () => {} }) {
    Object.assign(this, { requestsEl, logEl, statusEl, restartEl, where, files, onActivity });
    this.logN = 0; this.exN = 0; this.seen = new Set(); this.alive = true; this.history = [];
  }
  mount() {
    const r = this.requestsEl;
    r.innerHTML = `<form class="req-compose" autocomplete="off">
        <div class="req-line">
          <span class="select req-method-wrap"><select class="req-method" aria-label="Method">${["GET", "POST", "PUT", "PATCH", "DELETE"].map((m) => `<option>${m}</option>`).join("")}</select></span>
          <input class="input req-path" type="text" value="/health" spellcheck="false" aria-label="Path" placeholder="/applications?status=submitted">
          <button class="pill pill-white req-send" type="submit">${icon("arrowRight")}Send</button>
        </div>
        <details class="req-more"><summary>Headers</summary><textarea class="input req-headers" rows="2" spellcheck="false" placeholder="x-user-id: 3"></textarea></details>
        <textarea class="input req-body" rows="4" spellcheck="false" placeholder='{ "title": "Buy milk" }' hidden></textarea>
      </form>
      <ol class="exchanges"></ol>
      <p class="exchanges-empty">Requests from you and the interviewer show here.</p>`;
    const form = r.querySelector("form"), method = r.querySelector(".req-method"), body = r.querySelector(".req-body");
    const showBody = () => { body.hidden = !METHODS_WITH_BODY.has(method.value); };
    method.onchange = showBody; showBody();
    form.onsubmit = (e) => { e.preventDefault(); this.sendFromForm(); };
    // Ctrl+Enter in the body sends; in a round it must not also hand the floor to the interviewer.
    body.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); e.stopPropagation(); this.sendFromForm(); } });
    r.addEventListener("keydown", (e) => { this.onActivity(); if (e.key === "Enter" && e.ctrlKey) e.stopPropagation(); });
    if (this.restartEl) this.restartEl.onclick = () => this.restart();
    this.poll();
  }
  destroy() { this.alive = false; clearTimeout(this.timer); }
  async call(route, extra = {}) {
    const files = this.files();
    const r = await post(route, { ...this.where, ...(files ? { files } : {}), log_since: this.logN, ex_since: this.exN, ...extra });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || `the room answered ${r.status}`);
    return j;
  }
  // Every 1.5 s: hand over the latest files (the server restarts once they settle) and pick up what's new.
  async poll() {
    if (this.alive && !this.requestsEl.isConnected) this.alive = false;  // its page went away (a review, practice)
    if (!this.alive || this.polling) return;
    this.polling = true;
    clearTimeout(this.timer);
    try { this.apply(await this.call("/api/backend/sync", { start: true })); }
    catch (e) { this.setStatus("error", "Offline"); }
    this.polling = false;
    if (this.alive) this.timer = setTimeout(() => this.poll(), 1500);
  }
  pollNow() { if (!this.polling) this.poll(); }
  apply(state) {
    if (!state) return;
    const [tone, label] = SERVER_STATUS[state.status] || ["idle", state.status];
    this.setStatus(state.stale && state.status === "running" ? "busy" : tone, state.stale && state.status === "running" ? "Restarting soon" : label);
    for (const line of state.log || []) this.addLog(line);
    for (const ex of state.exchanges || []) this.addExchange(ex);
  }
  setStatus(tone, label) { if (this.statusEl) { this.statusEl.dataset.tone = tone; this.statusEl.textContent = label; } }
  addLog(line) {
    if (line.n <= this.logN) return;
    this.logN = line.n;
    if (!this.logEl) return;
    const el = document.createElement("span");
    el.className = "log-line log-" + line.stream;
    el.textContent = line.text + "\n";
    const atEnd = this.logEl.scrollHeight - this.logEl.scrollTop - this.logEl.clientHeight < 30;
    this.logEl.appendChild(el);
    while (this.logEl.childElementCount > 400) this.logEl.firstChild.remove();
    if (atEnd) this.logEl.scrollTop = this.logEl.scrollHeight;
  }
  addExchange(ex) {
    if (!ex || this.seen.has(ex.n)) return;  // a request's own reply and the next poll both carry it
    this.seen.add(ex.n);
    this.exN = Math.max(this.exN, ex.n);
    const list = this.requestsEl.querySelector(".exchanges");
    if (!list) return;
    list.prepend(exchangeItem(ex, () => this.send(ex.method, ex.path, ex.headers, ex.body)));
    this.requestsEl.querySelector(".exchanges-empty").hidden = true;
    while (list.childElementCount > 60) list.lastChild.remove();
  }
  sendFromForm() {
    const r = this.requestsEl;
    const method = r.querySelector(".req-method").value;
    const path = r.querySelector(".req-path").value.trim() || "/";
    const headers = {};
    for (const line of r.querySelector(".req-headers").value.split("\n")) {
      const m = line.match(/^\s*([\w-]+)\s*:\s*(.*)$/);
      if (m) headers[m[1]] = m[2];
    }
    const body = METHODS_WITH_BODY.has(method) ? r.querySelector(".req-body").value.trim() : "";
    if (body) { try { JSON.parse(body); } catch (e) { return notify(`The body isn't valid JSON (${e.message}).`, { tone: "info" }); } }
    this.send(method, path, headers, body);
  }
  async send(method, path, headers = {}, body = "") {
    this.onActivity();
    const btn = this.requestsEl.querySelector(".req-send");
    btn.disabled = true;
    try { this.addExchange(await this.call("/api/backend/request", { method, path, headers, body })); }
    catch (e) { notify("The request didn't reach the room: " + e.message); }
    btn.disabled = false;
    this.pollNow();  // what the handler printed, now rather than at the next poll
  }
  async restart() {
    this.setStatus("busy", "Restarting");
    try { this.apply(await this.call("/api/backend/restart")); } catch (e) { notify("The server didn't restart: " + e.message); }
  }
  // A full-stack preview's request (see PREVIEW_HTML's "server" mode): answered from their server.
  async fromPreview(d, frame) {
    let reply;
    try {
      const ex = await this.call("/api/backend/request", { method: d.method, path: d.path, headers: d.headers || {}, body: d.body || "", who: "preview" });
      this.addExchange(ex);
      reply = ex.error ? { error: ex.error } : { status: ex.status, body: ex.response, headers: ex.resp_headers || {} };
    } catch (e) { reply = { error: e.message }; }
    frame.contentWindow && frame.contentWindow.postMessage({ type: "server-response", id: d.id, ...reply }, "*");
  }
}

// One request and its response: a line you can open, and resend.
function exchangeItem(ex, resend) {
  const li = document.createElement("li");
  li.className = "exchange";
  const tone = ex.error ? "error" : ex.status >= 500 ? "error" : ex.status >= 400 ? "warn" : "ok";
  li.innerHTML = `<button class="ex-line" type="button" aria-expanded="false">
      ${ex.who !== "you" ? `<span class="ex-who" data-who="${escHtml(ex.who)}">${ex.who === "interviewer" ? "Interviewer" : "Preview"}</span>` : ""}
      <span class="ex-method">${escHtml(ex.method)}</span><span class="ex-path"></span>
      <span class="ex-status" data-tone="${tone}">${ex.error ? "No response" : ex.status}</span><span class="ex-ms">${ex.ms} ms</span></button>
    <div class="ex-detail" hidden></div>`;
  li.querySelector(".ex-path").textContent = ex.path;
  const detail = li.querySelector(".ex-detail");
  const pretty = (t) => { try { return JSON.stringify(JSON.parse(t), null, 2); } catch (_) { return t; } };
  const hdrs = Object.entries(ex.headers || {}).filter(([k]) => k.toLowerCase() !== "content-type").map(([k, v]) => `${k}: ${v}`).join("\n");
  detail.innerHTML = `${hdrs ? `<p class="ex-label">Request headers</p><pre></pre>` : ""}${ex.body ? `<p class="ex-label">Request body</p><pre></pre>` : ""}
    <p class="ex-label">${ex.error ? "What happened" : "Response" + (ex.resp_headers && ex.resp_headers["content-type"] ? ` <span>${escHtml(ex.resp_headers["content-type"])}</span>` : "")}</p><pre class="ex-response"></pre>
    <button class="pill pill-small ex-resend" type="button">${icon("undo")}Send again</button>`;
  const pres = detail.querySelectorAll("pre");
  let i = 0;
  if (hdrs) pres[i++].textContent = hdrs;
  if (ex.body) pres[i++].textContent = pretty(ex.body);
  pres[i].textContent = ex.error || pretty(ex.response || "") || "(empty body)";
  detail.querySelector(".ex-resend").onclick = resend;
  const line = li.querySelector(".ex-line");
  line.onclick = () => { detail.hidden = !detail.hidden; line.setAttribute("aria-expanded", String(!detail.hidden)); };
  // The interviewer's requests open by themselves: the user should see what it tried, and what came back.
  if (ex.who === "interviewer") { detail.hidden = false; line.setAttribute("aria-expanded", "true"); li.classList.add("from-interviewer"); }
  return li;
}

// The markup a ServerPanel lives in, for practice and review: requests above, the log below, a status and restart.
function serverBox(where, files) {
  const el = document.createElement("div");
  el.className = "server-box";
  el.innerHTML = `<div class="run-head"><span class="card-title">Your server</span><span class="status server-status" data-tone="idle">Not started</span>
      <button class="icon-btn icon-btn-small server-restart" type="button" aria-label="Restart the server" title="Restart">${icon("undo")}</button></div>
    <div class="server-requests"></div><p class="ex-label log-label">Server log</p><pre class="console server-log"></pre>`;
  const panel = new ServerPanel({ requestsEl: el.querySelector(".server-requests"), logEl: el.querySelector(".server-log"),
    statusEl: el.querySelector(".server-status"), restartEl: el.querySelector(".server-restart"), where, files });
  return { el, panel };
}

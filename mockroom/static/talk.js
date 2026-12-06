// Talking a round over with its interviewer, from the round's report (the server side is mockroom/talk.py).
//
// A drawer at the side of the report: the conversation so far (kept with the round, so it's there next time), a few
// ways to start, and a box to write in. Replies stream in as they're written. The interviewer is the room's orb, small,
// in the drawer's header, and it changes color the way it does in a round: blue at rest, mint while the user writes,
// violet while it thinks, amber while it answers. Loads before app.js and uses its helpers ($, post, escHtml, ...)
// only when it runs.

// draft: put the words in the box for them to finish, instead of sending them.
const TALK_STARTERS = [
  { icon: "coding", label: "Walk through another approach", chip: "Another approach", draft: "I thought of another approach after the round: " },
  { icon: "chart", label: "What would have made this a strong hire?", chip: "What a hire needed" },
  { icon: "book", label: "What should I drill before my next round like this?", chip: "What to drill" },
  { icon: "sparkle", label: "Ask me a follow-up you didn't get to.", chip: "Quiz me" },
];
const tk = { id: null, name: "", history: [], loaded: false, failed: "", busy: false, follow: true, orb: null, orbState: "", closeTimer: 0 };
const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// The report calls this with its round (or null when it isn't showing one). The conversation is fetched right away,
// so the button can say whether there's one to continue and the drawer opens on it with nothing to wait for.
function talkFor(id) {
  if (tk.id !== id) {
    Object.assign(tk, { id, name: "", history: [], loaded: false, failed: "", busy: false });
    $("talk").classList.remove("busy");
    drawTalk();
  }
  $("talk-open").hidden = !id;
  if (!id) { closeTalk(true); return; }
  if (!tk.busy) loadTalk();
}
function initTalk() {
  const drawer = $("talk"), input = $("talk-input"), list = $("talk-list");
  $("talk-open").onclick = openTalk;
  $("talk-close").onclick = () => closeTalk();
  $("talk-new").onclick = startOver;
  $("talk-jump").onclick = () => {
    tk.follow = true;
    list.scrollTo({ top: list.scrollHeight, behavior: tk.busy || reducedMotion() ? "auto" : "smooth" });
  };
  drawer.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !e.defaultPrevented) { e.preventDefault(); closeTalk(); }
  });
  input.addEventListener("input", composeChanged);
  input.addEventListener("focus", composeChanged);
  input.addEventListener("blur", composeChanged);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); sendTalk(input.value); }
  });
  $("talk-form").onsubmit = (e) => { e.preventDefault(); sendTalk(input.value); };
  // Follow a reply as it grows only while the user's at the end; scrolling up to read stops that until the user comes back down.
  // Growing content doesn't fire scroll events, so only their own scrolling (or ours, to the end) changes this. A scroll
  // event waits for the next frame, though, and a chunk landing first would pull them back down: so their wheel or
  // finger stops the following at once, and the scroll event only decides whether the user's back at the end.
  list.addEventListener("wheel", (e) => { if (e.deltaY < 0) tk.follow = false; }, { passive: true });
  list.addEventListener("touchmove", () => { tk.follow = false; }, { passive: true });
  list.addEventListener("scroll", () => { tk.follow = untilEnd() < 8; showJump(); }, { passive: true });
  list.addEventListener("click", copyFrom);
}

// ---------------- the drawer ----------------
function openTalk() {
  if (!tk.id) return;
  const drawer = $("talk");
  drawer.classList.remove("closing");
  drawer.hidden = false;
  document.body.classList.add("talk-open");
  $("talk-open").setAttribute("aria-expanded", "true");
  if (!tk.orb) {
    // Closing releases the orb's GPU context, and a canvas whose context was released can't get another: a new one.
    const canvas = Object.assign(document.createElement("canvas"), { id: "talk-orb", className: "talk-orb" });
    canvas.setAttribute("aria-hidden", "true");
    $("talk-orb").replaceWith(canvas);
    tk.orb = new Orb(canvas, { state: "listening", glow: 0.9 }); tk.orbState = "listening";
  }
  if (!tk.loaded && !tk.busy) loadTalk();
  tk.follow = true; toEnd();
  // On a phone, focusing the box would raise the keyboard over the conversation the user came to read.
  if (matchMedia("(pointer: fine)").matches) $("talk-input").focus({ preventScroll: true });
  else drawer.focus({ preventScroll: true });
}
// instant: leaving the report, where the drawer goes with it rather than sliding away.
function closeTalk(instant = false) {
  const drawer = $("talk");
  if (drawer.hidden) return;
  const hadFocus = drawer.contains(document.activeElement);
  document.body.classList.remove("talk-open");
  $("talk-open").setAttribute("aria-expanded", "false");
  const finish = () => {
    drawer.hidden = true; drawer.classList.remove("closing");
    if (tk.orb) { tk.orb.destroy(); tk.orb = null; }
  };
  if (hadFocus && !$("talk-open").hidden) $("talk-open").focus({ preventScroll: true });
  if (instant || reducedMotion()) { finish(); return; }
  drawer.classList.add("closing");
  // A timer of the slide's length (.talk.closing in style.css), not animationend: that event also bubbles up from
  // every animation inside the drawer, and doesn't come at all when a busy page drops the frame it ends on. Opening
  // again mid-slide takes "closing" off, and then there's nothing to finish.
  clearTimeout(tk.closeTimer);
  tk.closeTimer = setTimeout(() => { if (drawer.classList.contains("closing")) finish(); }, 240);
}
function setOrb(state) {
  if (!tk.orb || tk.orbState === state) return;
  tk.orbState = state; tk.orb.setState(state);
}

async function loadTalk() {
  const id = tk.id;
  try {
    const r = await post("/api/talk", { id });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || `the room answered ${r.status}`);
    if (id !== tk.id || tk.busy) return;
    Object.assign(tk, { name: j.name || "", history: j.history || [], loaded: true, failed: "" });
  } catch (e) {
    if (id !== tk.id) return;
    tk.failed = e.message;
  }
  drawTalk();
}

async function startOver() {
  if (!tk.history.length || tk.busy) return;
  const who = tk.name || "Your interviewer";
  if (!await confirmAlert({ title: "Start a new conversation?", text: `${who} starts fresh. This conversation stays saved.`, confirm: "Start over" })) return;
  try {
    const r = await post("/api/talk", { id: tk.id, start_over: true });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `the room answered ${r.status}`);
  } catch (e) {
    $("talk-list").append(talkError(`Couldn't start over: ${e.message}`, { label: "Try again", run: startOver }));
    toEnd();
    return;
  }
  tk.loaded = false;
  await loadTalk();
  $("talk-input").focus({ preventScroll: true });
}

// ---------------- drawing it ----------------
function drawTalk() {
  const who = tk.name || "Your interviewer", list = $("talk-list");
  $("talk-title").textContent = who;
  $("talk-round").textContent = roundLabel(tk.id);
  $("talk-open-label").textContent = tk.history.length ? (tk.name ? `Continue with ${tk.name}` : "Continue talking")
    : tk.name ? `Talk it over with ${tk.name}` : "Talk it over";
  $("talk-new").hidden = !tk.history.length || tk.busy;
  list.dataset.empty = String(tk.loaded && !tk.history.length);
  if (tk.failed) {
    list.replaceChildren(talkError(`The conversation didn't load: ${tk.failed}`, { label: "Try again", run: loadTalk }));
  } else if (!tk.history.length) {
    const intro = document.createElement("div");
    intro.className = "talk-empty";
    intro.innerHTML = `<h3>Talk it over${tk.name ? ` with ${escHtml(tk.name)}` : ""}</h3>
      <p>${escHtml(who)} has the whole round: your code, the scorecard, the answer key and any practice since.</p>`;
    list.replaceChildren(...(tk.loaded ? [intro] : []));
  } else {
    // Days are marked only when the conversation reaches back past today, as a returning one does.
    const marked = tk.history.some((m) => dayKey(m.at) !== dayKey());
    const els = [];
    let day = "";
    for (const m of tk.history) {
      if (marked && dayKey(m.at) !== day) { day = dayKey(m.at); els.push(dayRule(m.at)); }
      els.push(talkMessage(m.who, m.text));
    }
    list.replaceChildren(...els);
  }
  drawStarters();
  composeChanged();
  if (tk.follow) toEnd();
}
function drawStarters() {
  const box = $("talk-starters"), chips = tk.history.length > 0;
  box.dataset.mode = chips ? "chips" : "cards";
  box.replaceChildren(...TALK_STARTERS.map((s) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "talk-starter";
    if (chips) { b.textContent = s.chip; b.title = s.label; }
    else b.innerHTML = `${icon(s.icon, "talk-starter-icon")}<span>${escHtml(s.label)}</span>${icon("arrowRight", "talk-starter-go")}`;
    b.onclick = () => (s.draft ? draftTalk(s.draft) : sendTalk(s.label));
    return b;
  }));
}
function draftTalk(text) {
  const input = $("talk-input");
  input.value = text;
  input.focus();
  input.setSelectionRange(text.length, text.length);
  composeChanged();
}
// Everything that follows from what's in the box: its height, the send button, the starters, the orb's color.
function composeChanged() {
  const input = $("talk-input"), typed = input.value.trim().length > 0;
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, Math.round(innerHeight * 0.36)) + "px";
  $("talk-send").disabled = !typed || tk.busy;
  const box = $("talk-starters");
  box.hidden = !tk.loaded || !!tk.failed || tk.busy || (box.dataset.mode === "chips" && typed);
  if (!tk.busy) setOrb(typed && document.activeElement === input ? "hearing" : "listening");
}
function toEnd() { const l = $("talk-list"); l.scrollTop = l.scrollHeight; }
function untilEnd() { const l = $("talk-list"); return l.scrollHeight - l.scrollTop - l.clientHeight; }
const showJump = () => { $("talk-jump").hidden = untilEnd() < 160; };

// "Coding round · Acme · Dec 2", from the round's folder name (<date>-<time>-<mode>[-<company>][-<n>]).
function roundLabel(id) {
  const m = String(id || "").match(/^(\d{4})-(\d{2})-(\d{2})-\d{6}-([a-z]+)(?:-(.+?))?(?:-\d+)?$/);
  if (!m) return "";
  const when = new Date(+m[1], m[2] - 1, +m[3]).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  return [`${modeTitle(m[4])} round`, m[5] && capitalize(m[5].replace(/-/g, " ")), when].filter(Boolean).join("  ·  ");
}
// A local calendar day as YYYY-MM-DD (the server writes local times without a zone, which Date reads as local).
const dayKey = (at) => (at ? new Date(at) : new Date()).toLocaleDateString("sv");
function dayRule(at) {
  const el = document.createElement("div");
  el.className = "talk-day"; el.setAttribute("role", "separator");
  const key = dayKey(at), yesterday = dayKey(new Date(Date.now() - 864e5));
  el.innerHTML = `<span>${key === dayKey() ? "Today" : key === yesterday ? "Yesterday"
    : new Date(at).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>`;
  return el;
}

function talkMessage(who, text) {
  const el = document.createElement("div");
  el.className = "talk-msg talk-" + who;
  el.talkText = text;
  if (who === "you") {
    el.innerHTML = yourHtml(text);
    el.classList.toggle("has-code", !!el.querySelector(".talk-code"));
  } else el.innerHTML = `<div class="talk-prose">${chatMd(text)}</div>${replyActions()}`;
  return el;
}
const replyActions = () => `<div class="talk-actions"><button type="button" class="talk-act" data-copy="reply" aria-label="Copy reply" title="Copy reply">${icon("copy")}</button></div>`;
// A failure, in the conversation where it happened, with the one thing to do about it.
function talkError(message, ...actions) {
  const el = document.createElement("div");
  el.className = "talk-error"; el.setAttribute("role", "alert");
  el.innerHTML = `${icon("warn", "talk-error-icon")}<div><p>${inlineMd(message)}</p><div class="talk-error-actions"></div></div>`;
  el.querySelector(".talk-error-actions").append(...actions.map(({ label, run, quiet }) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = quiet ? "pill pill-small talk-quiet" : "pill pill-small"; b.textContent = label;
    b.onclick = () => { el.remove(); run(); };
    return b;
  }));
  return el;
}
async function copyFrom(e) {
  const b = e.target.closest("[data-copy]");
  if (!b || b.classList.contains("copied")) return;
  const text = b.dataset.copy === "code" ? b.closest(".talk-code").querySelector("code").textContent : b.closest(".talk-msg").talkText;
  try { await navigator.clipboard.writeText(text); } catch (_) { return; }
  const idle = b.innerHTML;
  b.classList.add("copied");
  b.innerHTML = idle.replace(/<svg[\s\S]*?<\/svg>/, icon("check")).replace(">Copy<", ">Copied<");
  setTimeout(() => { b.classList.remove("copied"); b.innerHTML = idle; }, 1400);
}

// ---------------- a turn ----------------
async function sendTalk(raw) {
  const text = String(raw || "").trim();
  if (!text || tk.busy || !tk.id || !tk.loaded) return;
  // The round (and its history) this turn belongs to, in case the user opens another round before the reply is done.
  const id = tk.id, history = tk.history, list = $("talk-list"), input = $("talk-input");
  setTalkBusy(true);
  input.value = ""; composeChanged();
  list.querySelector(".talk-empty")?.remove();
  list.dataset.empty = "false";
  const last = history[history.length - 1];
  if (last && dayKey(last.at) !== dayKey()) list.append(dayRule());
  const mine = talkMessage("you", text);
  const reply = document.createElement("div");
  reply.className = "talk-msg talk-them writing fresh";
  mine.classList.add("fresh");
  reply.setAttribute("aria-busy", "true");
  list.append(mine, reply);
  const stopThinking = thinkingIn(reply);
  setOrb("thinking");
  tk.follow = true; toEnd();
  let said = "", failed = "", prose = null;
  try {
    const r = await post("/api/talk/ask", { id, text });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `the room answered ${r.status}`);
    const reader = r.body.getReader(), dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const line = buf.slice(0, i); buf = buf.slice(i + 2);
        if (!line.startsWith("data: ")) continue;
        const ev = JSON.parse(line.slice(6));
        if (ev.kind === "say") {
          if (!prose) {
            stopThinking();
            reply.innerHTML = `<div class="talk-prose"></div>`;
            reply.classList.add("streaming");
            prose = reply.firstChild;
            if (id === tk.id) setOrb("speaking");
          }
          said += ev.text;
          prose.innerHTML = chatMd(said);
          if (id === tk.id && tk.follow) toEnd();
          else if (id === tk.id) showJump();
        } else if (ev.kind === "error") failed = ev.text;
      }
    }
  } catch (e) { failed = e.message; }
  stopThinking();
  reply.classList.remove("writing", "streaming");
  reply.removeAttribute("aria-busy");
  // Both put the conversation back as it's saved (without this exchange) before going again.
  const again = { label: "Try again", run: () => { drawTalk(); sendTalk(text); } };
  if (failed && !said) {
    mine.classList.add("unsent");
    reply.replaceWith(talkError(failed, again, { label: "Edit message", quiet: true, run: () => { drawTalk(); draftTalk(text); } }));
  } else if (failed) {
    // The server saves an exchange only once its reply is complete, so a cut-off one isn't kept: say so.
    reply.talkText = said;
    reply.innerHTML = `<div class="talk-prose">${chatMd(said)}</div>`;
    reply.after(talkError(`The reply was cut off, so it wasn't saved. ${failed}`, again));
  } else {
    const at = new Date().toISOString();
    history.push({ who: "you", text, at }, { who: "them", text: said, at });
    reply.talkText = said;
    reply.innerHTML = `<div class="talk-prose">${chatMd(said)}</div>${replyActions()}`;
  }
  if (id !== tk.id) return;
  setTalkBusy(false);
  if (tk.follow) toEnd(); else showJump();
  if (!$("talk").hidden && matchMedia("(pointer: fine)").matches) input.focus({ preventScroll: true });
}
function setTalkBusy(on) {
  tk.busy = on;
  $("talk").classList.toggle("busy", on);
  $("talk-new").hidden = on || !tk.history.length;
  if (!on) drawStarters();
  composeChanged();
}
// While the reply hasn't started: a small orb, thinking, and after a few seconds how long it's been, so a slow first
// word (a fresh process reading the whole round) reads as work, not as a hang. Returns the function that ends it.
function thinkingIn(el) {
  const who = tk.name || "Your interviewer";
  el.innerHTML = `<div class="talk-thinking"><canvas class="talk-thinking-orb" aria-hidden="true"></canvas>
    <span class="talk-thinking-text">${escHtml(who)} is thinking</span><span class="talk-thinking-time"></span></div>`;
  const orb = new Orb(el.querySelector("canvas"), { state: "thinking", glow: 0.8 });
  const began = Date.now(), time = el.querySelector(".talk-thinking-time");
  const clock = setInterval(() => {
    const s = Math.floor((Date.now() - began) / 1000);
    if (s >= 4) time.textContent = `${s}s`;
  }, 500);
  let over = false;
  return () => { if (over) return; over = true; clearInterval(clock); orb.destroy(); };
}

// ---------------- markdown ----------------
// What the user wrote, as they wrote it: their line breaks kept, `code` in backticks, and code (fenced, or pasted as an indented
// block of lines) shown as code.
function yourHtml(text) {
  const out = [], lines = String(text).replace(/\r/g, "").split("\n");
  const inline = (s) => escHtml(s).replace(/`([^`]+)`/g, "<code>$1</code>");
  let i = 0;
  while (i < lines.length) {
    const fence = lines[i].match(/^\s*```\s*([\w+-]*)/);
    if (fence) {
      const code = []; i++;
      while (i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i++]);
      i++;
      out.push(codeBlock(code.join("\n"), fence[1]));
      continue;
    }
    if (!lines[i].trim()) { i++; continue; }
    const block = [];
    while (i < lines.length && lines[i].trim() && !/^\s*```/.test(lines[i])) block.push(lines[i++]);
    if (block.length > 1 && block.slice(1).some((l) => /^(\t| {2,})\S/.test(l))) out.push(codeBlock(block.join("\n"), ""));
    else out.push(`<p>${block.map(inline).join("<br>")}</p>`);
  }
  return out.join("");
}
const PLAIN_LANGS = /^(text|txt|plain|console|sh|bash|shell|zsh|sql|http|output)$/;
// Unlabeled code is most often Python here (their rounds are), but only call it that when it looks like Python.
const looksPython = (code) => /^\s*(def|class|elif|for .+ in .+|while .+|if .+|import \w|from \w+ import)\b.*:?\s*$/m.test(code) && !/[{};]\s*$/m.test(code);
function codeBlock(code, lang) {
  lang = String(lang || "").toLowerCase();
  const py = /^(py|python)$/.test(lang) || (!lang && looksPython(code));
  const html = PLAIN_LANGS.test(lang) ? escHtml(code) : codeLinesHtml(code, py ? "python" : "jsx").join("\n");
  return `<div class="talk-code"><div class="talk-code-bar"><span>${escHtml(lang || (py ? "python" : "code"))}</span>`
    + `<button type="button" class="talk-copy" data-copy="code" aria-label="Copy code">${icon("copy")}<span>Copy</span></button></div>`
    + `<pre><code>${html}</code></pre></div>`;
}
// The light markdown the interviewer writes: paragraphs, lists, headings, quotes, tables, fenced code (highlighted),
// inline code. An unclosed fence runs to the end, so code being streamed in shows as code from its first line.
function chatMd(md) {
  const out = [];
  const lines = String(md).replace(/\r/g, "").split("\n");
  const isItem = (l) => /^\s*(?:[-*]|\d+\.)\s+/.test(l);
  const isRow = (l) => /^\s*\|.*\|\s*$/.test(l);
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    const fence = l.match(/^\s*```\s*([\w+-]*)/);
    if (fence) {
      const code = []; i++;
      while (i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i++]);
      i++;
      out.push(codeBlock(code.join("\n"), fence[1]));
      continue;
    }
    if (!l.trim()) { i++; continue; }
    // A table: consecutive "| a | b |" lines; the "|---|---|" line under the header only marks it as one.
    if (isRow(l)) {
      const rows = [];
      while (i < lines.length && isRow(lines[i])) rows.push(lines[i++]);
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const isRule = (r) => cells(r).every((c) => /^:?-{2,}:?$/.test(c));
      const head = rows.length > 1 && isRule(rows[1]) ? cells(rows[0]) : null;
      const body = rows.filter((r, k) => !isRule(r) && !(head && k === 0)).map(cells);
      out.push(`<div class="talk-table"><table>${head ? `<thead><tr>${head.map((c) => `<th>${richMd(c)}</th>`).join("")}</tr></thead>` : ""}
        <tbody>${body.map((r) => `<tr>${r.map((c) => `<td>${richMd(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
      continue;
    }
    const h = l.match(/^#{1,4}\s+(.*)/);
    if (h) { out.push(`<h4>${richMd(h[1])}</h4>`); i++; continue; }
    if (/^\s*>/.test(l)) {
      const quote = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) quote.push(lines[i++].replace(/^\s*>\s?/, ""));
      out.push(`<blockquote>${chatMd(quote.join("\n"))}</blockquote>`);
      continue;
    }
    if (isItem(l)) {
      const ordered = /^\s*\d+\./.test(l), start = ordered ? parseInt(l, 10) : 1, items = [];
      while (i < lines.length && (isItem(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && items.length))) {
        if (isItem(lines[i])) items.push(lines[i].replace(/^\s*(?:[-*]|\d+\.)\s+/, ""));
        else items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      out.push(`<${ordered ? `ol${start > 1 ? ` start="${start}"` : ""}` : "ul"}>${items.map((t) => `<li>${richMd(t)}</li>`).join("")}</${ordered ? "ol" : "ul"}>`);
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !/^\s*```/.test(lines[i]) && !isItem(lines[i]) && !/^#{1,4}\s/.test(lines[i])
      && !isRow(lines[i]) && !/^\s*>/.test(lines[i])) para.push(lines[i++].trim());
    out.push(`<p>${para.map(richMd).join("<br>")}</p>`);
  }
  return out.join("");
}

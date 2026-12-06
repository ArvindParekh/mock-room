// Pair's drawings: the pictures an answer can carry, for the moments words make them simulate in their head (a BFS
// queuing a cell twice, two pointers crossing, a list being re-linked, a DP table filling in).
//
// The model writes what is true (a 2x2 grid; (0,0) is current; (1,1) is queued twice), never where anything goes:
// models are good at the facts of a trace and poor at geometry, which is where hand-placed boxes and arrows go wrong.
// So every position, size and color is decided here, the same way each time. An answer carries one ```draw block of
// JSON (the format is in mockroom/prompts/pair.md); steps get a stepper.
//
// PAIR_DRAW.parse(source) -> spec or null;  PAIR_DRAW.render(spec, { inline }) -> an element (inline: markdown for
// the step notes, from pair.js).
const PAIR_DRAW = (() => {
  const SVG = "http://www.w3.org/2000/svg";
  const W = 384;  // the drawing's natural width: the panel's text column, so it shows at 1:1
  const MONO_W = 7.25;  // Geist Mono at 12px: an advance per character, for sizing boxes to their text

  // Six marks, each with one meaning everywhere, so a color never has to be learned twice.
  const TONES = ["cur", "next", "done", "bad", "good", "dim"];
  const SYNONYM = {
    cur: "cur", current: "cur", active: "cur", here: "cur", focus: "cur", popped: "cur", now: "cur",
    next: "next", queued: "next", queue: "next", frontier: "next", pending: "next", todo: "next", stack: "next", candidate: "next",
    done: "done", visited: "done", seen: "done", processed: "done", filled: "done", old: "done",
    bad: "bad", bug: "bad", wrong: "bad", error: "bad", problem: "bad", twice: "bad", conflict: "bad",
    good: "good", answer: "good", found: "good", result: "good", ok: "good", match: "good", best: "good",
    dim: "dim", ignored: "dim", skip: "dim", water: "dim", empty: "dim", unused: "dim", gone: "dim",
  };
  // Words that fit any problem; a drawing renames them for its own ("visited", "queued", "filled").
  const LEGEND = { cur: "current", next: "waiting", done: "done", bad: "the problem", good: "the answer", dim: "not in play" };
  const tone = (t) => SYNONYM[String(t || "").toLowerCase().trim()] || "";

  // ---------- reading the block ----------
  function parse(src) {
    const text = String(src || "").trim();
    for (const attempt of [text, text.replace(/,\s*([}\]])/g, "$1")]) {
      try { return normalize(JSON.parse(attempt)); } catch (_) { /* try the next repair */ }
    }
    return null;
  }
  const KINDS = ["grid", "array", "list", "tree", "graph", "queue", "stack", "set", "map"];
  const kindOf = (t) => KINDS.find((k) => t && t[k] !== undefined);
  // One picture or several steps: {show: [...]} | {steps: [{note, show}]} | a bare thing | a bare list of things.
  function normalize(j) {
    if (Array.isArray(j)) j = { show: j };
    if (j && kindOf(j)) j = { show: [j] };
    if (!j || typeof j !== "object") return null;
    let steps = Array.isArray(j.steps) ? j.steps : Array.isArray(j.frames) ? j.frames : [{ note: j.note, show: j.show }];
    steps = steps.map((s) => {
      if (s && kindOf(s)) s = { show: [s] };
      const show = (Array.isArray(s && s.show) ? s.show : s && s.show ? [s.show] : []).filter(kindOf);
      return { note: s && s.note ? String(s.note) : "", show };
    }).filter((s) => s.show.length || s.note);
    if (!steps.length) return null;
    const legend = {};
    if (j.legend && typeof j.legend === "object") for (const [k, v] of Object.entries(j.legend)) if (tone(k)) legend[tone(k)] = String(v);
    return { title: j.title ? String(j.title) : "", legend, steps: steps.slice(0, 16) };
  }

  // ---------- small helpers ----------
  let uid = 0;
  function el(name, attrs = {}, parent) {
    const n = document.createElementNS(SVG, name);
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null && v !== false) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }
  function text(parent, x, y, s, cls = "", attrs = {}) {
    const t = el("text", { x, y, class: cls, ...attrs }, parent);
    t.textContent = s;
    return t;
  }
  const label = (v) => {
    if (v === null || v === undefined) return "";
    if (Array.isArray(v)) return v.every((x) => typeof x !== "object") ? `(${v.join(",")})` : JSON.stringify(v);
    if (typeof v === "object") return JSON.stringify(v);
    return String(v);
  };
  const clip = (s, n) => (s.length > n ? s.slice(0, Math.max(1, n - 1)) + "…" : s);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  // Marks and tags are keyed "r,c" for grids, "i" for arrays and lists, a value or name for trees and graphs.
  // Accept the obvious variants the model may write: [r, c], "(r, c)", "r c".
  const key = (k) => String(Array.isArray(k) ? k.join(",") : k).replace(/[()\[\]\s]/g, "").replace(/;/g, ",");
  function marks(thing) {
    const out = new Map(), m = thing.mark || thing.marks;
    const add = (k, t) => { const tt = tone(t); if (tt) out.set(key(k), tt); };
    if (Array.isArray(m)) for (const e of m) { if (Array.isArray(e) && e.length >= 2) add(e.length > 2 ? e.slice(0, -1) : e[0], e[e.length - 1]); }
    else if (m && typeof m === "object") for (const [k, t] of Object.entries(m)) {
      if (Array.isArray(t) && TONES.includes(tone(k))) t.forEach((kk) => add(kk, k));  // {"bad": ["1,1", "0,1"]}
      else add(k, t);
    }
    return out;
  }
  function tags(thing) {
    const out = new Map();
    if (thing.tag && typeof thing.tag === "object") for (const [k, v] of Object.entries(thing.tag)) out.set(key(k), clip(String(v), 6));
    return out;
  }
  // Named pointers (l, r, mid, cur, prev...): {"l": 0, "r": 4} or {"l": [0, "bad"]}. Several on one spot share a tag.
  function pointers(thing) {
    const at = new Map();
    const p = thing.ptr || thing.ptrs || thing.pointers;
    if (p && typeof p === "object") for (const [name, v] of Object.entries(p)) {
      const [where, t] = Array.isArray(v) && v.length === 2 && tone(v[1]) ? v : [v, ""];
      if (where === null || where === undefined) continue;
      const k = key(where);
      const cur = at.get(k) || { names: [], tone: "" };
      cur.names.push(name); cur.tone = cur.tone || tone(t);
      at.set(k, cur);
    }
    return at;
  }
  function arrowDefs(svg) {
    const id = `pa${++uid}`;
    const defs = el("defs", {}, svg);
    for (const t of ["", ...TONES]) {
      const m = el("marker", { id: `${id}${t}`, viewBox: "0 0 8 8", refX: 7, refY: 4, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs);
      el("path", { d: "M1,1.2 L7,4 L1,6.8", class: `head ${t ? "t-" + t : ""}` }, m);
    }
    return (t) => `url(#${id}${t || ""})`;
  }
  // A straight arrow from one box to another that stops at their edges, not their centers.
  function arrow(svg, head, a, b, t, ra = 0, rb = 0, bend = 0) {
    const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
    const x1 = a.x + (dx / d) * ra, y1 = a.y + (dy / d) * ra, x2 = b.x - (dx / d) * rb, y2 = b.y - (dy / d) * rb;
    if (t === "halo") return el("line", { x1, y1, x2, y2, class: "halo" }, svg);
    if (!bend) return el("line", { x1, y1, x2, y2, class: `edge ${t ? "t-" + t : ""}`, "marker-end": head(t) }, svg);
    const mx = (x1 + x2) / 2 - (dy / d) * bend, my = (y1 + y2) / 2 + (dx / d) * bend;
    return el("path", { d: `M${x1},${y1} Q${mx},${my} ${x2},${y2}`, class: `edge ${t ? "t-" + t : ""}`, fill: "none", "marker-end": head(t) }, svg);
  }
  // A pointer: its names in a small tag, with a stem down (or up) to the thing it points at.
  function pointer(svg, head, x, yTip, names, t, up = false) {
    const s = names.join(", "), w = s.length * 6.4 + 10, h = 16, y = up ? yTip + 9 : yTip - 9 - h;
    el("line", { x1: x, y1: up ? y : y + h, x2: x, y2: yTip + (up ? 1 : -1), class: `stem ${t ? "t-" + t : ""}`, "marker-end": head(t) }, svg);
    el("rect", { x: x - w / 2, y, width: w, height: h, rx: 4, class: `ptr ${t ? "t-" + t : ""}` }, svg);
    text(svg, x, y + h / 2 + 0.5, s, `ptr-t ${t ? "t-" + t : ""}`);
  }
  function svgOf(w, h) {
    const svg = el("svg", { viewBox: `0 0 ${Math.ceil(w)} ${Math.ceil(h)}`, width: Math.ceil(w), height: Math.ceil(h), class: "pic" });
    return svg;
  }
  const used = new Set();  // the marks a drawing uses, for its legend
  const note = (t) => { if (t) used.add(t); return t; };

  // ---------- grid (also a DP table, with headers) ----------
  function grid(g) {
    let rows = (Array.isArray(g.grid) ? g.grid : []).slice(0, 14).map((r) => (Array.isArray(r) ? r : String(r).split("")).slice(0, 16));
    if (!rows.length) rows = [[]];
    const R = rows.length, C = Math.max(1, ...rows.map((r) => r.length));
    const rh = Array.isArray(g.rows) ? g.rows.map(label) : null, ch = Array.isArray(g.cols) ? g.cols.map(label) : null;
    const headW = rh ? clamp(Math.max(...rh.map((s) => s.length)) * 6.6 + 10, 16, 64) : 18, headH = 20;
    const gap = 3, s = clamp(Math.floor((W - headW - 4) / C) - gap, 18, 40);
    const fs = clamp(Math.round(s * 0.36), 10, 13);
    const mk = marks(g), tg = tags(g), pts = pointers(g), focus = g.focus !== undefined ? key(g.focus) : "";
    const ptTop = pts.size ? 30 : 0;
    const w = headW + C * (s + gap), h = ptTop + headH + R * (s + gap) + 2;
    const svg = svgOf(w, h), head = arrowDefs(svg);
    const cx = (c) => headW + c * (s + gap) + s / 2, cy = (r) => ptTop + headH + r * (s + gap) + s / 2;
    for (let c = 0; c < C; c++) text(svg, cx(c), ptTop + headH / 2 + 1, ch ? clip(ch[c] ?? "", 5) : String(c), "idx");
    for (let r = 0; r < R; r++) text(svg, headW / 2 - 2, cy(r) + 1, rh ? clip(rh[r] ?? "", 8) : String(r), "idx");
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const k = `${r},${c}`, t = note(mk.get(k)), v = label(rows[r][c]);
      el("rect", { x: cx(c) - s / 2, y: cy(r) - s / 2, width: s, height: s, rx: Math.min(6, s / 5), class: `cell ${t ? "t-" + t : ""}` }, svg);
      if (v) text(svg, cx(c), cy(r) + 1, clip(v, Math.max(1, Math.floor(s / (fs * 0.62)))), `val ${t ? "t-" + t : ""}`, { "font-size": fs });
      if (k === focus) el("rect", { x: cx(c) - s / 2 - 3, y: cy(r) - s / 2 - 3, width: s + 6, height: s + 6, rx: Math.min(8, s / 4), class: "ring" }, svg);
    }
    for (const a of Array.isArray(g.arrows) ? g.arrows : []) {
      const list = Array.isArray(a) ? a : [a.from, a.to, a.tone];
      const p = key(list[0]).split(",").map(Number), q = key(list[1]).split(",").map(Number);
      if ([...p, ...q].some((n) => !Number.isFinite(n))) continue;
      const from = { x: cx(p[1]), y: cy(p[0]) }, to = { x: cx(q[1]), y: cy(q[0]) }, t = note(tone(list[2]) || "cur");
      if (Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) > 1) arrow(svg, head, from, to, "halo", s * 0.26, s * 0.3);  // a long one crosses other cells
      arrow(svg, head, from, to, t, s * 0.26, s * 0.3);
    }
    for (const [k, b] of tg) {
      const [r, c] = k.split(",").map(Number);
      if (r >= 0 && c >= 0 && r < R && c < C) badge(svg, cx(c) + s / 2 - 2, cy(r) - s / 2 + 1, b, mk.get(k));
    }
    for (const [k, p] of pts) {
      const [r, c] = k.split(",").map(Number);
      if (r >= 0 && c >= 0 && r < R && c < C) pointer(svg, head, cx(c), cy(r) - s / 2 - (k === focus ? 3 : 0), p.names, note(p.tone));
    }
    return svg;
  }
  function badge(svg, x, y, s, t) {
    const w = s.length * 6 + 8;
    el("rect", { x: x - w + 4, y: y - 8, width: w, height: 14, rx: 7, class: `badge ${t ? "t-" + t : ""}` }, svg);
    text(svg, x - w / 2 + 4, y - 0.5, s, "badge-t");
  }

  // ---------- array (with pointers and a highlighted range) ----------
  function array(a) {
    const vals = (Array.isArray(a.array) ? a.array : String(a.array).split("")).slice(0, 24).map(label);
    const n = Math.max(1, vals.length), gap = 3;
    const longest = Math.max(1, ...vals.map((v) => v.length));
    const s = clamp(Math.floor((W - 8) / n) - gap, 20, Math.max(34, Math.min(64, longest * 7.4 + 12)));
    const mk = marks(a), tg = tags(a), pts = pointers(a);
    // arrows: what reads from what (a DP cell from an earlier one), as arcs under the index row.
    const arcs = (Array.isArray(a.arrows) ? a.arrows : []).map((e) => (Array.isArray(e) ? e : [e.from, e.to, e.tone]))
      .map(([i, j, t]) => [Number(i), Number(j), tone(t) || "cur"]).filter(([i, j]) => i >= 0 && j >= 0 && i < n && j < n && i !== j);
    const deepest = arcs.length ? Math.min(46, 12 + Math.max(...arcs.map(([i, j]) => Math.abs(i - j))) * 6) : 0;
    const top = pts.size ? 32 : 6, w = 4 + n * (s + gap), h = top + s + 22 + (arcs.length ? deepest + 8 : 0);
    const svg = svgOf(w, h), head = arrowDefs(svg);
    const cx = (i) => 4 + i * (s + gap) + s / 2, cy = top + s / 2;
    for (const sp of Array.isArray(a.span) ? (Array.isArray(a.span[0]) ? a.span : [a.span]) : []) {
      const [i, j, t] = sp, lo = Math.max(0, Math.min(i, j)), hi = Math.min(n - 1, Math.max(i, j));
      if (!Number.isFinite(lo) || !Number.isFinite(hi)) continue;
      el("rect", { x: cx(lo) - s / 2 - 3, y: top - 3, width: (hi - lo) * (s + gap) + s + 6, height: s + 6, rx: 7, class: `span t-${note(tone(t) || "cur")}` }, svg);
    }
    vals.forEach((v, i) => {
      const t = note(mk.get(String(i)));
      el("rect", { x: cx(i) - s / 2, y: top, width: s, height: s, rx: 5, class: `cell ${t ? "t-" + t : ""}` }, svg);
      text(svg, cx(i), cy + 1, clip(v, Math.max(1, Math.floor((s - 4) / 7.4))), `val ${t ? "t-" + t : ""}`);
      text(svg, cx(i), top + s + 12, String(i), "idx");
      if (tg.has(String(i))) badge(svg, cx(i) + s / 2 - 2, top + 1, tg.get(String(i)), t);
    });
    for (const [k, p] of pts) {
      const i = Number(k);
      if (Number.isInteger(i) && i >= 0 && i <= n) pointer(svg, head, cx(Math.min(i, n - 1)) + (i === n ? s / 2 + gap : 0), top - 3, p.names, note(p.tone));
    }
    const y0 = top + s + 23;
    arcs.forEach(([i, j, t]) => {
      const dip = Math.min(46, 12 + Math.abs(i - j) * 6), x1 = cx(i) + (j > i ? 3 : -3), x2 = cx(j) + (j > i ? -3 : 3);
      el("path", { d: `M${x1},${y0} C${x1},${y0 + dip} ${x2},${y0 + dip} ${x2},${y0 + 1}`, class: `edge t-${note(t)}`, "marker-end": head(t) }, svg);
    });
    return svg;
  }

  // ---------- linked list ----------
  // Drawn as on a whiteboard: links between neighbours sit in the row, pointing whichever way they point now (so a
  // half-reversed list reads "∅ ← 1 ← 2   3 → 4 → ∅"); any other link (a cycle, a skip) runs under the row in a
  // lane of its own.
  function list(l) {
    const vals = (Array.isArray(l.list) ? l.list : []).slice(0, 10).map(label);
    const n = vals.length, mk = marks(l), pts = pointers(l);
    if (!n) return empty("empty list");
    const next = vals.map((_, i) => (i + 1 < n ? i + 1 : null));
    if (l.next && typeof l.next === "object") for (const [i, j] of Object.entries(l.next)) {
      const ii = Number(i);
      if (ii >= 0 && ii < n) next[ii] = j === null || j === undefined || j === "null" || j === "None" ? null : Number(j);
    }
    if (Number.isInteger(l.cycle)) next[n - 1] = l.cycle;
    const longest = Math.max(1, ...vals.map((v) => v.length));
    const lead = next[0] === null && n > 1 ? 30 : 0;  // the head points at null: "∅ ←" before it
    const tail = next[n - 1] === null ? 30 : 0;
    const bw = clamp(longest * 7.4 + 18, 30, 56), bh = 28;
    const gap = clamp(Math.floor((W - lead - tail - n * bw) / Math.max(1, n - 1)), 16, 40);
    const far = next.map((j, i) => (j !== null && j >= 0 && j < n && Math.abs(j - i) !== 1 ? j : undefined));
    const lanes = far.filter((j) => j !== undefined).length;
    const midNull = next.some((j, i) => j === null && i > 0 && i < n - 1);
    const top = pts.size ? 34 : 6, w = lead + n * bw + (n - 1) * gap + tail + 4, h = top + bh + 8 + lanes * 13 + (midNull ? 16 : 0);
    const svg = svgOf(w, h), head = arrowDefs(svg);
    const x = (i) => lead + i * (bw + gap), cy = top + bh / 2;
    const toneOf = (i) => note(mk.get(String(i)));
    const linkTone = (i, j) => note(mk.get(`${i}-${j}`) || mk.get(`${i}->${j}`) || "");
    vals.forEach((v, i) => {
      const t = toneOf(i);
      el("rect", { x: x(i), y: top, width: bw, height: bh, rx: 7, class: `cell ${t ? "t-" + t : ""}` }, svg);
      text(svg, x(i) + bw / 2, cy + 1, clip(v, Math.floor((bw - 8) / 7.4)), `val ${t ? "t-" + t : ""}`);
    });
    let lane = 0;
    next.forEach((j, i) => {
      const lt = j === null ? "" : linkTone(i, j);
      if (j === null) {
        if (i === n - 1 && tail) { el("line", { x1: x(i) + bw + 2, y1: cy, x2: x(i) + bw + 15, y2: cy, class: "edge", "marker-end": head("") }, svg); text(svg, x(i) + bw + 23, cy + 1, "∅", "idx null"); }
        else if (i === 0 && lead) { el("line", { x1: x(0) - 2, y1: cy, x2: x(0) - 15, y2: cy, class: "edge", "marker-end": head("") }, svg); text(svg, x(0) - 23, cy + 1, "∅", "idx null"); }
        else { el("line", { x1: x(i) + bw / 2, y1: top + bh + 1, x2: x(i) + bw / 2, y2: top + bh + 9, class: "edge", "marker-end": head("") }, svg); text(svg, x(i) + bw / 2, top + bh + 17, "∅", "idx null"); }
        return;
      }
      if (!(j >= 0 && j < n)) return;
      const both = next[j] === i;  // two nodes pointing at each other: one arrow above the middle, one below
      const dy = both ? (i < j ? -6 : 6) : 0;
      if (j === i + 1) el("line", { x1: x(i) + bw + 2, y1: cy + dy, x2: x(j) - 2, y2: cy + dy, class: `edge ${lt ? "t-" + lt : ""}`, "marker-end": head(lt) }, svg);
      else if (j === i - 1) el("line", { x1: x(i) - 2, y1: cy + dy, x2: x(j) + bw + 2, y2: cy + dy, class: `edge ${lt ? "t-" + lt : ""}`, "marker-end": head(lt) }, svg);
      else {
        const y = top + bh + 7 + (lane++) * 13, x1 = x(i) + bw / 2 + (j < i ? -5 : 5), x2 = x(j) + bw / 2 + (j < i ? 5 : -5);
        el("path", { d: `M${x1},${top + bh + 1} L${x1},${y} L${x2},${y} L${x2},${top + bh + 2}`, class: `edge ${lt ? "t-" + lt : ""}`, fill: "none", "marker-end": head(lt) }, svg);
      }
    });
    for (const [k, p] of pts) {
      const i = Number(k);
      if (Number.isInteger(i) && i >= 0 && i < n) pointer(svg, head, x(i) + bw / 2, top - 3, p.names, note(p.tone));
      else if (/^(null|None|∅)$/.test(k)) pointer(svg, head, tail ? x(n - 1) + bw + 23 : lead ? x(0) - 23 : x(n - 1) + bw / 2, cy - 9, p.names, note(p.tone));
    }
    return svg;
  }

  // ---------- binary tree, from LeetCode's level order ----------
  function tree(tr) {
    const order = (Array.isArray(tr.tree) ? tr.tree : []).slice(0, 63);
    if (!order.length || order[0] === null) return empty("empty tree");
    const nodes = [{ v: label(order[0]), i: 0, depth: 0 }];
    const q = [nodes[0]];
    let k = 1;
    while (q.length && k < order.length) {
      const p = q.shift();
      for (const side of ["left", "right"]) {
        if (k >= order.length) break;
        const v = order[k];
        if (v !== null && v !== undefined) { const c = { v: label(v), i: k, depth: p.depth + 1, parent: p }; p[side] = c; nodes.push(c); q.push(c); }
        k++;
      }
    }
    // x by in-order position, y by depth: no two nodes collide, and the shape reads as a BST does.
    let pos = 0;
    (function walk(n) { if (!n) return; walk(n.left); n.x = pos++; walk(n.right); })(nodes[0]);
    const depth = Math.max(...nodes.map((n) => n.depth));
    const r = 14, dx = clamp((W - 2 * r - 8) / Math.max(1, pos - 1), 20, 46), dy = 46;
    const mk = marks(tr), pts = pointers(tr);
    const top = [...pts.keys()].some((kk) => kk === "#0" || kk === nodes[0].v) ? 38 : 4;
    const w = (pos - 1) * dx + 2 * r + 8, h = top + depth * dy + 2 * r + 6;
    const svg = svgOf(w, h), head = arrowDefs(svg);
    const X = (n) => 4 + r + n.x * dx, Y = (n) => top + r + n.depth * dy;
    const keyOf = (n) => [`#${n.i}`, n.v];
    const toneOf = (n) => keyOf(n).map((kk) => mk.get(kk)).find(Boolean);
    for (const n of nodes) if (n.parent) {
      const t = toneOf(n) === "bad" && toneOf(n.parent) ? "bad" : "";
      arrow(svg, () => null, { x: X(n.parent), y: Y(n.parent) }, { x: X(n), y: Y(n) }, t, r, r);
    }
    for (const n of nodes) {
      const t = note(toneOf(n));
      el("circle", { cx: X(n), cy: Y(n), r, class: `cell ${t ? "t-" + t : ""}` }, svg);
      text(svg, X(n), Y(n) + 1, clip(n.v, 3), `val ${t ? "t-" + t : ""}`, { "font-size": n.v.length > 2 ? 10.5 : 12 });
    }
    const tg = tags(tr);
    for (const n of nodes) { const b = keyOf(n).map((kk) => tg.get(kk)).find(Boolean); if (b) badge(svg, X(n) + r + 6, Y(n) - r + 3, b, toneOf(n)); }
    for (const [kk, p] of pts) {
      const n = nodes.find((m) => keyOf(m).includes(kk));
      if (n) pointer(svg, head, X(n), Y(n) - r - 2, p.names, note(p.tone));
    }
    return svg;
  }

  // ---------- graph ----------
  function graph(g) {
    const edges = (Array.isArray(g.graph) ? g.graph : Array.isArray(g.edges) ? g.edges : []).slice(0, 40)
      .map((e) => (Array.isArray(e) ? { a: label(e[0]), b: label(e[1]), w: e[2] !== undefined ? label(e[2]) : "" } : { a: label(e.from), b: label(e.to), w: e.label ? label(e.label) : "" }))
      .filter((e) => e.a && e.b);
    const names = [];
    for (const n of [...(Array.isArray(g.nodes) ? g.nodes.map(label) : []), ...edges.flatMap((e) => [e.a, e.b])]) if (!names.includes(n)) names.push(n);
    if (!names.length) return empty("empty graph");
    const N = names.slice(0, 16), idx = new Map(N.map((n, i) => [n, i]));
    const H = clamp(110 + N.length * 14, 120, 260);
    const P = layout(N.length, edges.filter((e) => idx.has(e.a) && idx.has(e.b)).map((e) => [idx.get(e.a), idx.get(e.b)]), W - 40, H - 30);
    const mk = marks(g), pts = pointers(g), top = pts.size ? 30 : 0;
    const svg = svgOf(W, H + top), head = arrowDefs(svg);
    const pt = (i) => ({ x: 20 + P[i][0], y: top + 15 + P[i][1] });
    const rOf = (n) => Math.max(14, n.length * 3.9 + 8);
    const pairs = new Set(edges.map((e) => `${e.a}\u0000${e.b}`));
    for (const e of edges) {
      if (!idx.has(e.a) || !idx.has(e.b)) continue;
      const t = note(mk.get(`${e.a}-${e.b}`) || mk.get(`${e.a}->${e.b}`) || (!g.directed && mk.get(`${e.b}-${e.a}`)) || "");
      const a = pt(idx.get(e.a)), b = pt(idx.get(e.b));
      const both = g.directed && pairs.has(`${e.b}\u0000${e.a}`);
      const line = g.directed ? arrow(svg, head, a, b, t, rOf(e.a), rOf(e.b) + 1, both ? 12 : 0)
        : el("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: `edge ${t ? "t-" + t : ""}` }, svg);
      void line;
      if (e.w) {
        const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, ww = e.w.length * 6.4 + 8;
        el("rect", { x: mx - ww / 2, y: my - 8, width: ww, height: 15, rx: 4, class: "wbox" }, svg);
        text(svg, mx, my, clip(e.w, 6), "w");
      }
    }
    N.forEach((n, i) => {
      const t = note(mk.get(n)), p = pt(i), rr = rOf(n);
      if (n.length > 2) el("rect", { x: p.x - rr, y: p.y - 14, width: 2 * rr, height: 28, rx: 14, class: `cell ${t ? "t-" + t : ""}` }, svg);
      else el("circle", { cx: p.x, cy: p.y, r: rr, class: `cell ${t ? "t-" + t : ""}` }, svg);
      text(svg, p.x, p.y + 1, clip(n, 8), `val ${t ? "t-" + t : ""}`);
    });
    const tg = tags(g);
    N.forEach((n, i) => { if (tg.has(n)) { const p = pt(i); badge(svg, p.x + rOf(n) + 6, p.y - 11, tg.get(n), mk.get(n)); } });
    for (const [k, p] of pts) if (idx.has(k)) { const q = pt(idx.get(k)); pointer(svg, head, q.x, q.y - 16, p.names, note(p.tone)); }
    return svg;
  }
  // Force-directed placement, deterministic (seeded from a circle), then fitted to the box.
  function layout(n, edges, w, h) {
    if (n === 1) return [[w / 2, h / 2]];
    const p = Array.from({ length: n }, (_, i) => [Math.cos((2 * Math.PI * i) / n - Math.PI / 2), Math.sin((2 * Math.PI * i) / n - Math.PI / 2)]);
    const k = Math.sqrt(4 / n);
    for (let it = 0, temp = 0.12; it < 260; it++, temp *= 0.985) {
      const d = p.map(() => [0, 0]);
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        let dx = p[i][0] - p[j][0], dy = p[i][1] - p[j][1], dist = Math.hypot(dx, dy) || 0.01;
        const f = (k * k) / dist; dx /= dist; dy /= dist;
        d[i][0] += dx * f; d[i][1] += dy * f; d[j][0] -= dx * f; d[j][1] -= dy * f;
      }
      for (const [a, b] of edges) {
        if (a === b) continue;
        let dx = p[a][0] - p[b][0], dy = p[a][1] - p[b][1], dist = Math.hypot(dx, dy) || 0.01;
        const f = (dist * dist) / k; dx /= dist; dy /= dist;
        d[a][0] -= dx * f; d[a][1] -= dy * f; d[b][0] += dx * f; d[b][1] += dy * f;
      }
      for (let i = 0; i < n; i++) {
        const len = Math.hypot(d[i][0], d[i][1]) || 1;
        p[i][0] += (d[i][0] / len) * Math.min(len, temp); p[i][1] += (d[i][1] / len) * Math.min(len, temp);
      }
    }
    const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const sx = w / (x1 - x0 || 1), sy = h / (y1 - y0 || 1), sc = Math.min(sx, sy * 1.6);
    const ox = (w - (x1 - x0) * sc) / 2, oy = (h - (y1 - y0) * Math.min(sc, sy)) / 2;
    return p.map(([x, y]) => [ox + (x - x0) * sc, oy + (y - y0) * Math.min(sc, sy)]);
  }

  // ---------- queue, stack, set, map: a row of chips ----------
  function chips(c) {
    const kind = ["queue", "stack", "set", "map"].find((k) => c[k] !== undefined);
    let items = c[kind];
    if (kind === "map") items = Array.isArray(items) ? items.map((e) => (Array.isArray(e) ? `${label(e[0])}: ${label(e[1])}` : label(e)))
      : Object.entries(items || {}).map(([k, v]) => `${k}: ${label(v)}`);
    else items = (Array.isArray(items) ? items : []).map(label);
    const mapKeys = kind === "map" ? (Array.isArray(c.map) ? c.map.map((e) => key(Array.isArray(e) ? e[0] : e)) : Object.keys(c.map || {}).map(key)) : [];
    const more = items.length > 16 ? items.length - 16 : 0;
    items = items.slice(0, 16);
    const name = c.label ? String(c.label) : kind, nameW = name.length * 6.6 + 14;
    const mk = marks(c), ch = 24, gap = 5;
    // Lay the chips out in rows that wrap at the drawing's width.
    const place = [];
    let x = nameW, y = 0;
    items.forEach((s, i) => {
      const w = clip(s, 22).length * MONO_W + 16;
      if (x + w > W && x > nameW) { x = nameW; y += ch + 8; }
      // A chip with no mark of its own takes its cell's mark from a grid in the same step: "(1,1)" in the queue is
      // colored as (1,1) is in the grid, so the two read as one thing.
      const own = mk.get(String(i)) || (kind === "map" ? mk.get(mapKeys[i]) : mk.get(key(s)));
      place.push({ s: clip(s, 22), x, y, w, t: note(own || (c._cells && c._cells.get(key(s))) || "") });
      x += w + gap;
    });
    const h = y + ch + (kind === "queue" || kind === "stack" ? 15 : 3);
    const svg = svgOf(Math.max(x, nameW + 60, ...place.map((p) => p.x + p.w)) + (more ? 40 : 0), h + 2);
    text(svg, 0, ch / 2 + 1, name, "name l");
    if (!items.length) text(svg, nameW, ch / 2 + 1, "empty", "idx l");
    place.forEach((p) => {
      el("rect", { x: p.x, y: p.y + 1, width: p.w, height: ch - 2, rx: 6, class: `cell chip ${p.t ? "t-" + p.t : ""}` }, svg);
      text(svg, p.x + p.w / 2, p.y + ch / 2 + 1, p.s, `val ${p.t ? "t-" + p.t : ""}`);
    });
    if (more) text(svg, x + 4, y + ch / 2 + 1, `+${more}`, "idx l");
    if (items.length && kind === "queue") text(svg, place[0].x + place[0].w / 2, place[0].y + ch + 10, "front", "idx");
    if (items.length && kind === "stack") { const l = place[place.length - 1]; text(svg, l.x + l.w / 2, l.y + ch + 10, "top", "idx"); }
    return svg;
  }
  function empty(s) {
    const svg = svgOf(120, 22);
    text(svg, 0, 12, s, "idx l");
    return svg;
  }

  // ---------- one step: its things, each with its label ----------
  function thing(t) {
    const kind = kindOf(t);
    const draw = { grid, array, list, tree, graph, queue: chips, stack: chips, set: chips, map: chips }[kind];
    const wrap = document.createElement("div");
    wrap.className = `thing ${kind}`;
    if (t.label && !["queue", "stack", "set", "map"].includes(kind)) {
      const l = document.createElement("div");
      l.className = "thing-label"; l.textContent = String(t.label);
      wrap.appendChild(l);
    }
    try { wrap.appendChild(draw(t)); } catch (e) { console.warn("Pair: couldn't draw a", kind, e); return null; }
    return wrap;
  }

  // ---------- the whole drawing, with its stepper ----------
  function render(spec, { inline = (s) => s } = {}) {
    used.clear();
    const box = document.createElement("div");
    box.className = "draw";
    const n = spec.steps.length;
    const frames = document.createElement("div"), notes = document.createElement("div");
    frames.className = "frames"; notes.className = "notes";
    spec.steps.forEach((s, i) => {
      const f = document.createElement("div");
      f.className = "frame" + (i ? "" : " on");
      const cells = new Map();
      for (const t of s.show) if (t.grid !== undefined) for (const [k, v] of marks(t)) if (v !== "cur" && !cells.has(k)) cells.set(k, v);
      const before = new Set(used);
      used.clear();
      for (const t of s.show) { if (cells.size && kindOf(t) && ["queue", "stack", "set"].includes(kindOf(t))) t._cells = cells; const d = thing(t); if (d) f.appendChild(d); }
      f.dataset.marks = [...used].join(" ");  // the legend shows only the marks this step uses
      f.setAttribute("role", "img");
      f.setAttribute("aria-label", (s.note || spec.title || "A drawing").replace(/[`*]/g, ""));
      for (const t of before) used.add(t);
      frames.appendChild(f);
      const p = document.createElement("p");
      p.className = "step-note" + (i ? "" : " on");
      p.innerHTML = s.note ? inline(s.note) : "";
      notes.appendChild(p);
    });
    if (spec.title || n > 1) {
      const head = document.createElement("div");
      head.className = "draw-head";
      head.innerHTML = `<span class="draw-title"></span>` + (n > 1 ? `<span class="stepper"><button type="button" class="prev" aria-label="Previous step">`
        + `<svg viewBox="0 0 24 24"><path d="M15 18L9 12L15 6"/></svg></button><span class="count">1 / ${n}</span>`
        + `<button type="button" class="next" aria-label="Next step"><svg viewBox="0 0 24 24"><path d="M9 18L15 12L9 6"/></svg></button></span>` : "");
      head.querySelector(".draw-title").innerHTML = spec.title ? inline(spec.title) : `${n} steps`;
      box.appendChild(head);
    }
    if (spec.steps.some((s) => s.note)) box.appendChild(notes);
    box.appendChild(frames);
    const legend = [...TONES].filter((t) => used.has(t));
    if (legend.length) {
      const lg = document.createElement("div");
      lg.className = "legend";
      for (const t of legend) {
        const s = document.createElement("span");
        s.dataset.mark = t;
        s.innerHTML = `<i class="sw t-${t}"></i>`;
        s.append(spec.legend[t] || LEGEND[t]);
        lg.appendChild(s);
      }
      box.appendChild(lg);
    }
    function showLegend(at) {
      const lg = box.querySelector(".legend");
      if (!lg) return;
      const on = new Set((frames.children[at].dataset.marks || "").split(" "));
      for (const s of lg.children) s.hidden = !on.has(s.dataset.mark);
      lg.hidden = ![...lg.children].some((s) => !s.hidden);
    }
    if (n > 1) {
      box.dataset.steps = n;
      let at = 0;
      const go = (i) => {
        at = clamp(i, 0, n - 1);
        frames.children[at].classList.add("on");
        [...frames.children].forEach((f, j) => f.classList.toggle("on", j === at));
        [...notes.children].forEach((p, j) => p.classList.toggle("on", j === at));
        showLegend(at);
        box.querySelector(".count").textContent = `${at + 1} / ${n}`;
        box.querySelector(".prev").disabled = at === 0;
        box.querySelector(".next").disabled = at === n - 1;
      };
      box.step = (d) => { go(at + d); return at; };
      box.querySelector(".prev").onclick = () => go(at - 1);
      box.querySelector(".next").onclick = () => go(at + 1);
      // A click on the picture moves on too, and from the last step back to the first.
      frames.onclick = () => go(at === n - 1 ? 0 : at + 1);
      go(0);
    }
    return box;
  }

  return { parse, render };
})();

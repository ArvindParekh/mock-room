// You (#/you): their practice as scripts/insights.py reads it: what to do next, weekly trends, recurring mistakes,
// repetition, how the user practices, their mock rounds, and what the app changed for them. Loads before app.js and uses its helpers ($, post,
// icon, escHtml, inlineMd, viewToken, shortDate) only when it runs.

async function renderYou() {
  const token = viewToken;
  $("yu-sub").textContent = "Loading…";
  let p;
  try {
    const r = await post("/api/insights", {});
    p = await r.json();
    if (!r.ok) throw new Error(p.error || "the server said no");
  } catch (e) {
    if (token !== viewToken) return;
    $("yu-sub").textContent = `Didn't load: ${e.message}.`;
    return;
  }
  if (token !== viewToken) return;
  drawYou(p);
}

function drawYou(p) {
  const s = p.summary;
  const day = new Date(p.date + "T12:00");
  $("yu-eyebrow").textContent = "You · " + day.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
  $("yu-sub").textContent = [`Last 14 days: ${s.days_active} days practiced`, `${s.attempts} attempts on ${s.problems} problems`,
    `${s.new} new, ${s.new_solved} solved without an algorithm hint`, `${s.reps} reps`,
    s.streak > 1 && `${s.streak}-day streak`].filter(Boolean).join(" · ");
  drawYouNext(p);
  drawTrends(p.weeks);
  drawHurts(p);
  drawHabits(p);
  drawYouLoop(p);
  drawYouMocks(p.mocks);
  const ad = $("yu-adapted");
  ad.replaceChildren();
  // reps.py words each added rep as "<title> is in your reps"; under one heading the suffix would only repeat.
  const added = / is in your reps$/;
  const addRow = (what, why) => {
    const row = document.createElement("div"); row.className = "rp-why-row";
    const w = document.createElement("b"); w.textContent = capitalize(what);
    // A reason that ends in a quote of their own sentence already carries its period.
    const y = document.createElement("span"); y.textContent = capitalize(why).replace(/[.!?]*$/, (m) => m || ".");
    row.append(w, y);
    ad.appendChild(row);
  };
  for (const x of p.adapted.filter((x) => !added.test(x.what))) addRow(x.what, x.why);
  const reps = p.adapted.filter((x) => added.test(x.what));
  if (reps.length) {
    yuSection(ad, "Added to your reps");
    for (const x of reps) addRow(x.what.replace(added, ""), x.why);
  }
}

function drawYouNext(p) {
  const box = $("yu-next");
  box.replaceChildren();
  const head = document.createElement("div");
  head.innerHTML = `<p class="eyebrow">Next</p>`;
  box.appendChild(head);
  if (!p.next.length) {
    const e = document.createElement("p"); e.className = "pb-lede";
    e.textContent = "Nothing urgent. Do today's reps, then new problems in Practice.";
    box.appendChild(e);
    return;
  }
  p.next.forEach((x, i) => {
    const row = document.createElement(x.link ? "a" : "div");
    row.className = "yu-step";
    if (x.link) row.href = x.link;
    row.innerHTML = `<span class="yu-step-n">${i + 1}</span><span class="yu-step-body"><b></b><span></span></span>${x.link ? icon("arrowRight") : ""}`;
    row.querySelector("b").textContent = x.title;
    row.querySelector(".yu-step-body span").textContent = x.why;
    box.appendChild(row);
  });
}

// Small multiples: one measure per chart, one hue, its own scale (never two measures on one axis). The bars carry
// their value on hover, and the latest week's value is written out, so the chart is never the only way to read it.
const TRENDS = [
  { key: "new", title: "New problems tried", note: "", better: "up" },
  { key: "new_solved", title: "New problems solved without an algorithm hint", note: "Python questions don't count as hints", better: "up" },
  { key: "errors_per_problem", title: "Errors Pair explained, per problem", note: "lower is better", better: "down" },
  { key: "at_pace", title: "Due reps done within target time", note: "same-day extras don't count", better: "up" },
  { key: "again_fresh", title: "Missed problems redone within 2 days", note: "", better: "up" },
];
function drawTrends(weeks) {
  const box = $("yu-trends");
  box.replaceChildren();
  if (!weeks.length) { box.innerHTML = `<p class="q-empty">Nothing yet.</p>`; return; }
  for (const t of TRENDS) {
    const vals = weeks.map((w) => w[t.key]);
    const max = Math.max(1e-9, ...vals.filter((v) => v != null));
    const last = vals[vals.length - 1];
    const card = document.createElement("div"); card.className = "yu-trend";
    card.innerHTML = `<div class="yu-trend-head"><span class="yu-trend-title"></span><span class="yu-trend-now"></span></div>
      <div class="yu-bars" role="img"></div><div class="yu-trend-note"></div>`;
    card.querySelector(".yu-trend-title").textContent = t.title;
    card.querySelector(".yu-trend-now").textContent = `this week: ${last ?? "–"}`;
    const note = card.querySelector(".yu-trend-note");
    if (t.note) note.textContent = t.note; else note.remove();
    const bars = card.querySelector(".yu-bars");
    bars.setAttribute("aria-label", `${t.title}, by week: ` + weeks.map((w, i) => `${w.label} ${vals[i] ?? "none"}`).join(", "));
    weeks.forEach((w, i) => {
      const col = document.createElement("div"); col.className = "yu-col";
      const v = vals[i];
      col.title = `Week of ${w.label}: ${v == null ? "no data" : v}` + (t.key === "at_pace" ? ` of ${w.recalls} recalls` : "")
        + (t.key === "new_solved" ? ` of ${w.new} new` : "") + (t.key === "again_fresh" ? ` of ${w.beaten} missed` : "");
      // A zero is drawn as nothing above the baseline, not a sliver that reads as "a little".
      col.innerHTML = `<span class="yu-bar${!v ? " empty" : ""}" style="height:${!v ? 0 : Math.max(4, (v / max) * 100)}%"></span><span class="yu-col-label"></span>`;
      col.querySelector(".yu-col-label").textContent = w.label;
      bars.appendChild(col);
    });
    box.appendChild(card);
  }
}

// Repetition: what the user didn't solve alone comes back while fresh and gets written again; the core algorithms get
// under five minutes. Each row is a count; today's redos are in Next, so they aren't repeated here.
function drawYouLoop(p) {
  const lp = p.loop, core = p.core, card = $("yu-loop-card"), box = $("yu-loop");
  card.hidden = !lp && !core;
  box.replaceChildren();
  if (lp) {
    const st = lp.stats;
    const of = (n) => `${n} of ${st.beaten}`;
    yuRow(box, `<b>Not solved alone</b><span>failed, or needed an algorithm hint</span>`, String(st.beaten));
    if (st.beaten) {
      yuRow(box, `<b>Redone within 2 days</b>`, of(st.fresh));
      yuRow(box, `<b>Redone later</b>`, of(st.later));
      yuRow(box, `<b>Not redone yet</b>`, of(st.waiting));
      if (st.fresh + st.later) yuRow(box, `<b>Solved alone on the redo</b><span>${st.beat_again} missed again</span>`, `${st.stuck} of ${st.fresh + st.later}`);
    }
  }
  if (core) {
    yuRow(box, `<b>Core algorithms under 5 min</b><span>from blank, 2 days in a row</span>`, `${core.under} of ${core.total}`, "#/reps");
  }
}

function yuSection(box, title) {
  const h = document.createElement("p"); h.className = "q-group-title yu-h"; h.textContent = title;
  box.appendChild(h);
}
function yuRow(box, main, side, href) {
  const row = document.createElement(href ? "a" : "div");
  row.className = "yu-row";
  if (href) row.href = href;
  const a = document.createElement("span"); a.className = "yu-row-main"; a.innerHTML = main;
  row.appendChild(a);
  if (side) { const b = document.createElement("span"); b.className = "yu-row-side"; b.append(side); row.appendChild(b); }
  box.appendChild(row);
  return row;
}
const levelChip = (lv) => pbChip({ new: "rep not started", learning: "rep: learning", fluent: "rep: fluent" }[lv] || lv,
  lv === "fluent" ? "good" : lv === "learning" ? "mid" : "none");

function drawHurts(p) {
  const box = $("yu-hurts");
  box.replaceChildren();
  const py = p.python.slice(0, 6);
  if (py.length) {
    yuSection(box, "Python you keep asking Pair about");
    for (const x of py) {
      yuRow(box, `<b>${escHtml(x.title)}</b><span>${x.days} day${x.days === 1 ? "" : "s"} · last ${shortDate(x.last)}, ${escHtml(x.problem)}: ${inlineMd(x.said)}</span>`,
        levelChip(x.rep_level), `#/rep/${x.rep}${x.rep_level === "new" ? "/learn" : ""}`);
    }
  }
  const er = p.errors;
  if (er.kinds.length) {
    yuSection(box, `Errors Pair explained · ${er.total} total`);
    for (const k of er.kinds.slice(0, 5)) {
      yuRow(box, `<b>${escHtml(k.kind)}</b><span>${k.last_7_days} in the last 7 days · ${escHtml(k.problems.slice(0, 3).join(", "))}</span>`,
        String(k.times));
    }
  }
  const pt = p.patterns;
  if (pt.tripped.length) {
    yuSection(box, "Patterns not solved alone · last 30 days");
    for (const t of pt.tripped.slice(0, 6)) {
      const blocks = t.blocks.map((b) => `<a href="#/rep/${b.id}${b.level === "new" ? "/learn" : ""}">${escHtml(b.title)}</a> (${b.level})`).join(", ");
      yuRow(box, `<b>${escHtml(t.name)}</b><span>${t.times} time${t.times === 1 ? "" : "s"} · last ${shortDate(t.last)}, ${escHtml(t.problem)}. `
        + (blocks ? `Reps: ${blocks}.` : "No rep for it yet.") + `</span>`);
    }
  }
  if (pt.untested.length) {
    yuSection(box, "Untested here (only old solves)");
    yuRow(box, `<span>${escHtml(pt.untested.join(", "))}</span>`);
  }
}

function drawHabits(p) {
  const h = p.habits, box = $("yu-habits");
  box.replaceChildren();
  const hour = (n) => new Date(2026, 0, 1, n).toLocaleTimeString(undefined, { hour: "numeric" });
  if (h.peak_hours) yuRow(box, `<b>When</b><span>Mostly ${hour(h.peak_hours[0])} to ${hour(h.peak_hours[1])}.`
    + (Object.keys(h.weekdays).length ? ` Days active: ${escHtml(Object.entries(h.weekdays).map(([d, n]) => `${d} ${n}`).join(", "))}.` : "") + `</span>`);
  if (h.redo_share != null) yuRow(box, `<b>Redos of solved problems</b><span>of your ${h.attempts} attempts</span>`, `${Math.round(h.redo_share * 100)}%`);
  if (h.over_limit.length) {
    const row = yuRow(box, `<b>Past the time limit</b><span>${escHtml(h.over_limit.slice(-4).map((x) => `${x.problem} (${x.minutes} min${x.wall_clock ? ", tab open" : ""})`).join(", "))}.`
      + (h.over_limit.some((x) => x.wall_clock) ? ` "Tab open": old timer, counted idle time.` : "") + `</span>`);
    row.title = "Easy 30 min, Medium 45, Hard 60";
  }
  if (h.unlogged.length) yuRow(box, `<b>Worked on, never logged</b><span>${escHtml(h.unlogged.slice(-4).map((x) => `${x.problem} (${shortDate(x.date)})`).join(", "))}. Unlogged problems don't come back for review.</span>`, null, "#/today");
  if (h.asked_for_answer.length) yuRow(box, `<b>Asked Pair for the full solution</b><span>${escHtml([...new Set(h.asked_for_answer.map((x) => x[0]))].join(", "))}</span>`);
  if (h.frustrated.length) yuRow(box, `<b>Frustrated in Pair</b><span>${escHtml([...new Set(h.frustrated.map((x) => x.problem))].join(", "))}</span>`);
  if (h.idle_share != null) yuRow(box, `<b>Active time</b><span>share of the time a problem was open</span>`, `${Math.round((1 - h.idle_share) * 100)}%`);
  if (!box.children.length) box.innerHTML = `<p class="q-empty">Shows after a few days of practice.</p>`;
}

function drawYouMocks(ms) {
  $("yu-mocks-card").hidden = !ms.length;
  const box = $("yu-mocks");
  box.replaceChildren();
  const tone = (v) => (/^(strong )?hire/i.test(v) ? "good" : /lean hire/i.test(v) ? "mid" : /lean no/i.test(v) ? "warn" : "bad");
  for (const m of ms.slice().reverse()) {
    yuRow(box, `<b>${escHtml(m.kind)}, ${shortDate(m.date)}</b><span>${escHtml(m.topic)}</span>` + (m.fix ? `<span class="yu-fix">Fix first: ${escHtml(m.fix)}</span>` : ""),
      pbChip(m.verdict, tone(m.verdict)));
  }
}

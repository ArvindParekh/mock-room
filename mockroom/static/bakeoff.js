// The bake-off: one reading of a known script, transcribed live by every engine at once, scored on the server.
const $ = (id) => document.getElementById(id);
let setup, mic, bars, orb, runs = [];

async function init() {
  hydrateIcons(); hydrateKeys();
  bars = new LevelBars($("meter"), 7);
  // The orb listens while the user reads: mint and moving with their voice, so the user can see the room hearing them.
  orb = new Orb($("lab-orb"), { state: "listening", glow: 1.1 });
  setup = await (await post("/api/setup")).json();
  for (const p of setup.bakeoff_script) { const li = document.createElement("li"); li.textContent = p; $("script").appendChild(li); }
  const svc = setup.services;
  // Each cloud engine runs twice, with and without the round's vocabulary, to show what the hints are worth.
  const plan = [];
  for (const k of ["assemblyai", "deepgram"]) if (svc[k]) plan.push([k, true], [k, false]);
  plan.push(["chrome", false]);
  runs = plan.map(([service, hints]) => ({ service, hints, name: service + (service !== "chrome" && !hints ? " (no hints)" : ""), text: "", partial: "" }));
  $("engines").textContent = runs.map((r) => engineLabel(r.name)).join(", ");
  $("go").onclick = go;
  $("done").onclick = finish;
}
const status = (text) => { $("status-text").textContent = text; };
// Runs keep their ids ("deepgram (no hints)") as keys, because data/stt-bakeoff.json is keyed by them; people see names.
const ENGINE_NAMES = { assemblyai: "AssemblyAI", deepgram: "Deepgram", chrome: "Chrome" };
const engineLabel = (name) => name.replace(/^\w+/, (k) => ENGINE_NAMES[k] || k).replace("(no hints)", "without hints");

async function go() {
  const label = $("go").querySelector(".cta-label");
  $("go").disabled = true; $("go").classList.add("loading"); label.textContent = "Connecting…";
  status("Connecting to every engine…");
  mic = new Mic();
  try { await mic.start(); } catch (e) {
    status("The microphone didn't start: " + e.message);
    $("go").disabled = false; $("go").classList.remove("loading"); label.textContent = "Start reading";
    return;
  }
  for (const r of runs) {
    r.listener = new LISTENERS[r.service]({
      keyterms: r.hints ? setup.bakeoff_keyterms : [], patience: "normal",
      prompt: r.hints ? "A spoken software engineering job interview. The candidate talks about code, algorithms, systems and their projects." : "",
      onPartial: (t) => { r.partial = t; },
      onTurn: (t) => { r.text = (r.text + " " + t).trim(); r.partial = ""; },
      onError: (m) => { r.error = m; },
    });
    try { await r.listener.open(); } catch (e) { r.error = e.message; r.listener = null; }
  }
  mic.sinks.add((pcm) => { for (const r of runs) if (r.listener) r.listener.feed(pcm); });
  orb.setState("hearing");
  const loop = () => {
    if (!mic.ctx) { bars.set(0); orb.setLevel(0); return; }
    bars.set(mic.level * 1.6); orb.setLevel(Math.min(1, mic.level * 1.8)); requestAnimationFrame(loop);
  };
  loop();
  const failed = runs.filter((r) => r.error).map((r) => `${r.name}: ${r.error}`);
  $("recorder").dataset.state = "recording";
  status(failed.length ? "Some engines didn't connect (" + failed.join("; ") + "). Read anyway." : "Recording. Read the script from the top.");
  $("go").hidden = true;
  $("done").hidden = false;
}

async function finish() {
  $("done").disabled = true; $("done").textContent = "Scoring…";
  orb.setState("thinking");
  $("recorder").dataset.state = "idle";
  status("Finishing up…");
  for (const r of runs) if (r.listener) r.listener.endTurnNow();
  await new Promise((res) => setTimeout(res, 2500));
  for (const r of runs) if (r.listener) r.listener.close();
  mic.stop();
  const results = {};
  for (const r of runs) results[r.name] = (r.text + " " + r.partial).trim();
  const j = await (await post("/api/bakeoff", { script: setup.bakeoff_script.join(" "), results })).json();
  $("done").hidden = true;
  orb.setState("listening");
  const best = Object.keys(j.scored)[0];
  status(best ? `Done. ${engineLabel(best)} heard you best.` : "Done.");
  $("results").hidden = false;
  for (const [name, v] of Object.entries(j.scored)) {
    const tr = document.createElement("tr");
    if (name === best) tr.className = "best";
    const service = name.split(" ")[0];
    const cells = [engineLabel(name), (v.wer * 100).toFixed(1) + "%", v.terms, v.missed.join(", ") || "None"];
    cells.forEach((text, i) => {
      const td = document.createElement("td"); td.textContent = text;
      if (i === 1 || i === 2) td.className = "num";
      if (i === 3) td.className = "missed";
      tr.appendChild(td);
    });
    const td = document.createElement("td");
    if (!name.includes("no hints")) {
      const b = document.createElement("button"); b.className = "pill pill-small"; b.textContent = "Use this";
      b.onclick = () => {
        try { localStorage.setItem("mockroom.stt", JSON.stringify(service)); } catch (_) {}
        for (const other of $("rows").querySelectorAll("button")) { other.textContent = "Use this"; other.disabled = false; }
        b.textContent = "Selected"; b.disabled = true;
      };
      td.appendChild(b);
    }
    tr.appendChild(td); $("rows").appendChild(tr);
  }
  for (const [name, text] of Object.entries(results)) {
    const p = document.createElement("p"); const s = document.createElement("strong"); s.textContent = engineLabel(name) + ": ";
    p.append(s, text || "(nothing)"); $("transcripts").appendChild(p);
  }
  $("results").scrollIntoView({ behavior: "smooth", block: "start" });
}
init();

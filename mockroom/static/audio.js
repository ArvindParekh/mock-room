// Speech in and out for the Mock Room, shared by the interview room and the bake-off page.
//
// In: one Mic feeds 16 kHz PCM to a Listener. AssemblyAI and Deepgram Flux stream it to the vendor over a
// WebSocket opened with a short-lived token from our server (keys stay in the folder's .env), and each decides for itself
// when the user has finished a turn, from the words as well as the silence. Chrome's built-in recognizer is the fallback.
// Out: a Voice plays the interviewer's lines through our server's TTS relay, or Chrome's own speech synthesis.
// (Kokoro in the browser was tried and dropped: on a typical laptop it ran about 3x slower than real time.)

const TOKEN = window.ROOM_TOKEN;
async function post(path, body, opts = {}) {
  return fetch(path, { method: "POST", headers: { "Content-Type": "application/json", "X-Room-Token": TOKEN },
    body: JSON.stringify(body || {}), ...opts });
}

// ---------------- microphone ----------------
class Mic {
  constructor() { this.sinks = new Set(); this.level = 0; this.silenced = false; }
  async start() {
    if (this.ctx) return;
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    this.ctx = new AudioContext({ sampleRate: 16000 });
    await this.ctx.audioWorklet.addModule("/pcm-worklet.js");
    const node = new AudioWorkletNode(this.ctx, "pcm-capture");
    node.port.onmessage = (e) => {
      this.level = e.data.level;
      // Silenced (the interviewer is talking and the user has no headphones): keep the stream's clock running with
      // silence, so the engine's notion of time and pauses stays right.
      const pcm = this.silenced ? new ArrayBuffer(e.data.pcm.byteLength) : e.data.pcm;
      for (const sink of this.sinks) sink(pcm);
    };
    this.ctx.createMediaStreamSource(this.stream).connect(node);
    // A worklet that isn't connected to the output may never be scheduled; a muted gain keeps it running.
    const sink = this.ctx.createGain(); sink.gain.value = 0; node.connect(sink).connect(this.ctx.destination);
  }
  stop() {
    if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
    if (this.ctx) this.ctx.close();
    this.ctx = null; this.stream = null;
  }
}

// ---------------- listeners ----------------
// Every listener reports the same three things:
//   onPartial(text)   what the user is saying right now (the unfinished turn)
//   onTurn(text)      the engine thinks the user finished a turn; text is that turn, final and formatted
//   onError(message)
// and accepts: feed(pcm), setContext(lastInterviewerLine), endTurnNow(), close().
const PATIENCE = {
  // AssemblyAI's Pro model: silence (ms) needed before it may end a turn, when confident and at most.
  assemblyai: { quick: { mode: "balanced" }, normal: { mode: "max_accuracy" },
    patient: { mode: "max_accuracy", min_turn_silence: 900, max_turn_silence: 4500 } },
  // Deepgram Flux: how sure its end-of-turn model must be, and the silence after which it ends the turn anyway.
  deepgram: { quick: { eot_threshold: 0.7, eot_timeout_ms: 3000 }, normal: { eot_threshold: 0.8, eot_timeout_ms: 5000 },
    patient: { eot_threshold: 0.9, eot_timeout_ms: 8000 } },
  chrome: { quick: 1800, normal: 2600, patient: 4000 },
};

class SocketListener {
  constructor(opts) {
    this.opts = { keyterms: [], patience: "normal", prompt: "", onPartial() {}, onTurn() {}, onError() {}, onReady() {},
      ...opts };
    this.closing = false; this.ws = null; this.failures = 0; this.lastPartial = "";
  }
  async open() {
    if (this.closing) return;
    const r = await post("/api/stt-token", { service: this.service });
    const t = await r.json();
    if (!r.ok) throw new Error(t.error || "no token");
    if (this.closing) return;
    const { url, protocols } = this.connection(t);
    await new Promise((resolve, reject) => {
      const ws = new WebSocket(url, protocols);
      ws.binaryType = "arraybuffer";
      let opened = false;
      ws.onopen = () => {
        opened = true;
        if (this.closing) { ws.close(); resolve(); return; }  // close() ran while this was still connecting
        this.ws = ws; resolve();
      };
      ws.onerror = () => { if (!opened) reject(new Error(`${this.label} connection failed`)); };
      ws.onmessage = (e) => {
        if (typeof e.data !== "string") return;
        // A vendor can accept the socket and then close it (a limit, an auth problem); only a session that got
        // as far as its first message resets the failure count, so that case still ends in a visible error.
        this.failures = 0;
        this.message(JSON.parse(e.data));
      };
      ws.onclose = (e) => {
        if (!opened) { reject(new Error(`${this.label} refused the connection (${e.code} ${e.reason})`)); return; }
        if (this.ws !== ws) return;
        this.ws = null;
        if (this.closing) return;
        // The user may have been mid-sentence when the line dropped: keep those words rather than leave them hanging
        // as a partial (which would also block every hand-off until the user spoke again).
        if (this.lastPartial) { const t = this.lastPartial; this.lastPartial = ""; this.opts.onTurn(t); }
        this.reconnect(`${e.code} ${e.reason}`);
      };
    });
  }
  // Sessions end on their own (time limits, network blips). Reopen quietly with backoff; give up loudly.
  reconnect(why) {
    if (this.closing) return;
    if (++this.failures > 5) { this.opts.onError(`${this.label} keeps disconnecting (${why}); reload to try again, or type.`); return; }
    setTimeout(() => this.open().catch((err) => this.reconnect(err.message)), 500 * this.failures);
  }
  partial(t) { this.lastPartial = t; this.opts.onPartial(t); }
  turn(t) { this.lastPartial = ""; this.opts.onTurn(t); }
  feed(pcm) { if (this.ws && this.ws.readyState === 1) this.ws.send(pcm); }
  sendJson(obj) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(obj)); }
  setContext() {}
  close() {
    this.closing = true;
    const ws = this.ws;
    if (ws) { this.sendJson(this.closeMessage); setTimeout(() => ws.close(), 300); }
  }
}

class AssemblyListener extends SocketListener {
  get service() { return "assemblyai"; }
  get label() { return "AssemblyAI"; }
  get closeMessage() { return { type: "Terminate" }; }
  connection(t) {
    const p = new URLSearchParams({ speech_model: "universal-3-6-pro", sample_rate: "16000", encoding: "pcm_s16le",
      token: t.token });
    for (const [k, v] of Object.entries(PATIENCE.assemblyai[this.opts.patience] || {})) p.set(k, String(v));
    const terms = this.opts.keyterms.filter((x) => x.length <= 50).slice(0, 100);
    if (terms.length) p.set("keyterms_prompt", JSON.stringify(terms));
    if (this.opts.prompt) p.set("prompt", this.opts.prompt.slice(0, 1700));
    return { url: "wss://streaming.assemblyai.com/v3/ws?" + p, protocols: undefined };
  }
  message(m) {
    if (m.type === "Begin") { this.config = m.configuration; this.opts.onReady(this); }
    else if (m.type === "Turn") {
      if (m.end_of_turn) this.turn(m.transcript || "");
      else this.partial(m.transcript || "");
    } else if (m.type === "Error") this.opts.onError(`AssemblyAI: ${m.error} (${m.error_code})`);
  }
  // The interviewer's last line tells the model what answer to expect, which is most of what fixes "threats".
  setContext(text) { if (text) this.sendJson({ type: "UpdateConfiguration", agent_context: text.slice(-1700) }); }
  endTurnNow() { this.sendJson({ type: "ForceEndpoint" }); }
}

class DeepgramListener extends SocketListener {
  get service() { return "deepgram"; }
  get label() { return "Deepgram"; }
  get closeMessage() { return { type: "CloseStream" }; }
  connection(t) {
    const p = new URLSearchParams({ model: "flux-general-en", encoding: "linear16", sample_rate: "16000" });
    for (const [k, v] of Object.entries(PATIENCE.deepgram[this.opts.patience] || {})) p.set(k, String(v));
    // Flux allows 100 terms but only 500 tokens in all; the most specific ones come first in our lists.
    let budget = 450;
    for (const term of this.opts.keyterms) {
      const cost = term.split(/\s+/).length + 1;
      if (cost > budget) break;
      budget -= cost; p.append("keyterm", term);
    }
    // A short-lived token if the key may mint one, otherwise the key itself (see voice.py).
    return { url: "wss://api.deepgram.com/v2/listen?" + p, protocols: [t.kind, t.token] };
  }
  message(m) {
    if (m.type === "Connected") this.opts.onReady(this);
    else if (m.type === "TurnInfo") {
      if (m.event === "EndOfTurn") this.turn(m.transcript || "");
      else if (m.event === "Update" || m.event === "StartOfTurn" || m.event === "TurnResumed") this.partial(m.transcript || "");
    } else if (m.type === "Error") this.opts.onError(`Deepgram: ${m.description || m.code}`);
  }
  endTurnNow() { this.sendJson({ type: "ForceEndTurn" }); }
}

// Chrome's recognizer listens to the mic itself and knows nothing about turns, so a pause timer ends them.
class ChromeListener {
  constructor(opts) {
    this.opts = { patience: "normal", onPartial() {}, onTurn() {}, onError() {}, onReady() {}, ...opts };
    this.pending = ""; this.interim = ""; this.lastHeard = 0; this.active = false; this.closing = false; this.paused = false;
    // Result indices already handed over. A forced hand-off sends interim words that Chrome finalizes a moment
    // later under the same index; without this they would go out a second time.
    this.maxIndex = -1; this.skipUpTo = -1;
  }
  get label() { return "Chrome"; }
  async open() {
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!R) throw new Error("This browser has no built-in speech recognition.");
    const rec = new R(); rec.lang = "en-US"; rec.continuous = true; rec.interimResults = true;
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        this.maxIndex = Math.max(this.maxIndex, i);
        if (i <= this.skipUpTo) continue;
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) this.pending = (this.pending + " " + t).trim(); else interim += t;
      }
      this.interim = interim.trim(); this.lastHeard = Date.now();
      this.opts.onPartial((this.pending + " " + this.interim).trim());
    };
    rec.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") { this.closing = true; this.opts.onError("The microphone is blocked for this page."); }
    };
    rec.onend = () => { this.active = false; if (!this.closing && !this.paused) setTimeout(() => this.start(), 150); };
    this.rec = rec; this.start();
    this.timer = setInterval(() => this.check(), 200);
    this.opts.onReady(this);
  }
  start() {
    if (this.active || this.closing || this.paused) return;
    // Each recognition session numbers its results from zero again.
    try { this.rec.start(); this.active = true; this.maxIndex = -1; this.skipUpTo = -1; } catch (_) {}
  }
  check() {
    const pause = PATIENCE.chrome[this.opts.patience] || 2600;
    if (this.pending && !this.interim && Date.now() - this.lastHeard > pause) this.emit();
  }
  emit() {
    const t = (this.pending + " " + this.interim).trim();
    this.pending = ""; this.interim = ""; this.skipUpTo = this.maxIndex;
    if (t) this.opts.onTurn(t);
  }
  feed() {}
  setContext() {}
  // Chrome can still be finalizing the last words; give it a moment before handing over.
  endTurnNow() { setTimeout(() => this.emit(), 600); }
  // Without headphones Chrome would transcribe the interviewer's own voice, so it pauses while that plays.
  setPaused(p) { this.paused = p; if (p && this.active) { try { this.rec.stop(); } catch (_) {} } else if (!p) this.start(); }
  close() { this.closing = true; clearInterval(this.timer); try { this.rec.abort(); } catch (_) {} }
}

const LISTENERS = { assemblyai: AssemblyListener, deepgram: DeepgramListener, chrome: ChromeListener };
const LISTENER_NAMES = { assemblyai: "AssemblyAI Universal-3.6 Pro", deepgram: "Deepgram Flux", chrome: "Chrome (built-in)" };

// ---------------- voices ----------------
// say(text) queues a sentence; endTurn() marks the end of the interviewer's reply; stop() cuts it off. At most two
// lines are fetched at once (the one playing and the next), which keeps the next sentence ready without using up
// Chrome's six connections to the room, already held by the Neovim stream and the turn itself.
const MAX_TTS_CHARS = 1500;  // the relay takes up to 2000; a longer batch is split rather than refused
function splitText(text, max) {
  const out = []; let cur = "";
  for (const w of text.split(/\s+/)) {
    if (cur && cur.length + w.length + 1 > max) { out.push(cur); cur = ""; }
    cur = cur ? cur + " " + w : w.slice(0, max);
  }
  if (cur) out.push(cur);
  return out;
}
class Voice {
  constructor(opts) {
    this.opts = { service: "deepgram", voice: "flux-alexis-en", rate: 1.05, fallback: null,
      onIdle() {}, onError() {}, onSpoken() {}, ...opts };
    this.queue = []; this.sources = new Set(); this.running = false; this.held = ""; this.firstOfTurn = true;
    this.ctx = null; this.next = 0; this.chromeCount = 0;
    this.epoch = 0;  // bumped by stop(), so audio fetched before an interruption is never scheduled after it
  }
  get speaking() { return this.running || this.queue.length > 0 || this.sources.size > 0 || this.chromeCount > 0 || !!this.held; }
  audio() {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      // Everything plays through one analyser, so the room can show the voice's real loudness.
      this.out = this.ctx.createAnalyser(); this.out.fftSize = 1024; this.out.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") this.ctx.resume();
    return this.ctx;
  }
  // Loudness of what's playing right now (RMS, about 0 to 0.3 for speech), or null for Chrome's voice, whose audio
  // the page can't reach.
  get level() {
    if (this.chromeCount > 0) return null;
    if (!this.out || !this.sources.size) return 0;
    const a = this.levelBuf || (this.levelBuf = new Float32Array(this.out.fftSize));
    this.out.getFloatTimeDomainData(a);
    let sum = 0;
    for (let i = 0; i < a.length; i++) sum += a[i] * a[i];
    return Math.sqrt(sum / a.length);
  }

  say(text) {
    const t = text.trim(); if (!t) return;
    // A run of text with no sentence break can be long; no single request may exceed what the relay accepts.
    if (t.length > MAX_TTS_CHARS) { for (const piece of splitText(t, MAX_TTS_CHARS)) this.say(piece); return; }
    // Gemini's free tier counts requests, so after the first sentence (sent alone, for speed) the rest of the
    // reply goes as one request. Anything already held stays in order behind it, whatever the service now is.
    if (this.held || (this.opts.service === "gemini" && !this.firstOfTurn)) {
      if (this.held.length + t.length > MAX_TTS_CHARS) { this.enqueue(this.held); this.held = ""; }
      this.held = (this.held + " " + t).trim();
      return;
    }
    this.firstOfTurn = false;
    this.enqueue(t);
  }
  endTurn() {
    if (this.held) { const t = this.held; this.held = ""; this.enqueue(t); }
    this.firstOfTurn = true;
    this.checkIdle();
  }
  enqueue(text) {
    if (this.opts.service === "chrome") return this.chromeSay(text);
    this.queue.push({ text, ctrl: new AbortController(), epoch: this.epoch });
    this.prefetch();
    if (!this.running) this.run();
  }
  prefetch() {
    for (const item of this.queue.slice(0, 2)) {
      if (!item.response) {
        item.response = post("/api/tts", { service: this.opts.service, voice: this.opts.voice, text: item.text },
          { signal: item.ctrl.signal });
        item.response.catch(() => {});  // handled when the item plays; this only silences "unhandled rejection"
      }
    }
  }
  async run() {
    this.running = true;
    while (this.queue.length) {
      const item = this.queue[0];
      try {
        this.prefetch();
        await this.playStream(item);
      } catch (e) {
        if (e.name !== "AbortError" && item.epoch === this.epoch) { this.failover(e); continue; }
      }
      if (this.queue[0] === item) this.queue.shift();
    }
    this.running = false;
    this.checkIdle();
  }
  // The service failed (a used-up free tier, a network error). Switch to the fallback voice, or Chrome's, and
  // re-request everything still waiting, in order, from the new one.
  failover(e) {
    const fb = this.opts.fallback;
    this.opts.fallback = null;
    if (fb) { this.opts.service = fb.service; this.opts.voice = fb.voice; } else this.opts.service = "chrome";
    this.opts.onError(e.message, fb ? `Deepgram's ${fb.voice.replace(/-en$/, "")}` : "Chrome's voice");
    const texts = this.queue.map((it) => { it.ctrl.abort(); return it.text; });
    this.queue = [];
    for (const t of texts) {
      if (this.opts.service === "chrome") this.chromeSay(t);
      else this.queue.push({ text: t, ctrl: new AbortController(), epoch: this.epoch });
    }
  }
  async playStream(item) {
    const r = await item.response;
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `voice failed (${r.status})`);
    const rate = +(r.headers.get("X-Sample-Rate") || 24000);
    const reader = r.body.getReader(); let carry = null; let spoken = false;
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      if (item.epoch !== this.epoch) { reader.cancel().catch(() => {}); return; }
      let bytes = value;
      if (carry) { const b = new Uint8Array(carry.length + bytes.length); b.set(carry); b.set(bytes, carry.length); bytes = b; carry = null; }
      if (bytes.length % 2) { carry = bytes.slice(-1); bytes = bytes.slice(0, -1); }
      if (!bytes.length) continue;
      const pcm = new Int16Array(bytes.buffer, bytes.byteOffset, bytes.length / 2);
      const f = new Float32Array(pcm.length);
      for (let i = 0; i < pcm.length; i++) f[i] = pcm[i] / 32768;
      this.schedule(f, rate, spoken ? null : item.text);
      spoken = true;
    }
  }
  schedule(samples, rate, text) {
    const ctx = this.audio();
    const buf = ctx.createBuffer(1, samples.length, rate);
    buf.copyToChannel(samples, 0);
    const src = ctx.createBufferSource(); src.buffer = buf; src.connect(this.out);
    // A small lead keeps chunk boundaries gapless; after a pause, start right away.
    this.next = Math.max(this.next, ctx.currentTime + 0.03);
    src.start(this.next);
    const epoch = this.epoch;
    if (text) setTimeout(() => { if (epoch === this.epoch) this.opts.onSpoken(text); }, Math.max(0, (this.next - ctx.currentTime) * 1000));
    this.next += buf.duration;
    this.sources.add(src);
    src.onended = () => { this.sources.delete(src); this.checkIdle(); };
  }
  checkIdle() { if (!this.speaking) this.opts.onIdle(); }
  chromeSay(text) {
    const u = new SpeechSynthesisUtterance(text);
    const v = speechSynthesis.getVoices().find((x) => /Google US English/.test(x.name)) || null;
    if (v) u.voice = v;
    u.rate = this.opts.rate;
    this.chromeCount++;
    let done = false;
    const epoch = this.epoch;
    const finish = () => { if (done || epoch !== this.epoch) return; done = true; this.chromeCount = Math.max(0, this.chromeCount - 1); this.checkIdle(); };
    u.onend = finish; u.onerror = finish;
    // Chrome's network voices sometimes never fire onend; the safety timer starts when the line starts. And an
    // utterance Chrome drops without ever starting it is given up on after a generous wait, or the room would wait
    // for the interviewer forever.
    u.onstart = () => { if (epoch !== this.epoch) return; this.opts.onSpoken(text); setTimeout(finish, 4000 + (text.length / 12) * 1000 / u.rate); };
    setTimeout(() => { if (!speechSynthesis.speaking && !speechSynthesis.pending) finish(); }, 15000 + (text.length / 8) * 1000);
    speechSynthesis.speak(u);
  }
  stop() {
    this.epoch++;
    for (const item of this.queue) item.ctrl.abort();
    this.queue = []; this.held = ""; this.firstOfTurn = true;
    for (const s of this.sources) { try { s.stop(); } catch (_) {} }
    this.sources.clear(); this.next = 0;
    speechSynthesis.cancel(); this.chromeCount = 0;
  }
}

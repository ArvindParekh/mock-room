// The only part of Pair that talks to the Mock Room server. Content scripts can't reach localhost from LeetCode's
// origin without a permission prompt, and the server trusts this extension's own origin, so every request comes
// through here. Answers stream back over a port, one event at a time.
const DEFAULTS = { port: 8765, proactive: "gentle", inline: true };

async function base() {
  const { port } = await chrome.storage.sync.get(DEFAULTS);
  return `http://127.0.0.1:${port}`;
}

async function postJson(path, body) {
  const r = await fetch((await base()) + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}),
  });
  let data = null;
  try { data = await r.json(); } catch (_) { /* an empty or HTML body */ }
  return { ok: r.ok, status: r.status, data };
}

// The server sends server-sent events (data: {...}\n\n); forward each one as it arrives.
async function stream(path, body, send) {
  const r = await fetch((await base()) + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}),
  });
  if (!r.ok || !r.body) {
    let data = null;
    try { data = await r.json(); } catch (_) {}
    send({ kind: "error", status: r.status, text: (data && data.error) || `Mock Room error ${r.status}.` });
    send({ kind: "done" });
    return;
  }
  const reader = r.body.getReader(), dec = new TextDecoder();
  let buf = "", finished = false;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const chunk = buf.slice(0, i); buf = buf.slice(i + 2);
        const line = chunk.split("\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        let event;
        try { event = JSON.parse(line.slice(6)); } catch (_) { continue; }
        if (event.kind === "done") finished = true;
        send(event);
      }
    }
  } catch (_) {
    if (!finished) send({ kind: "error", text: "The answer was cut off. Ask again." });
  }
  // However the stream ended, the page must hear "done", or it would wait forever and stop helping.
  if (!finished) send({ kind: "done" });
}

chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "pair") return;
  let alive = true;
  port.onDisconnect.addListener(() => { alive = false; });
  const send = (msg) => { if (alive) port.postMessage(msg); };
  port.onMessage.addListener(async (msg) => {
    try {
      if (msg.type === "stream") {
        await stream(msg.path, msg.body, (event) => send({ id: msg.id, event }));
      } else {
        send({ id: msg.id, ...(await postJson(msg.path, msg.body)) });
      }
    } catch (e) {
      // fetch throws only when nothing answers on the port: the Mock Room isn't running.
      const offline = { kind: "error", offline: true, text: "The Mock Room isn't running." };
      send(msg.type === "stream" ? { id: msg.id, event: offline } : { id: msg.id, ok: false, status: 0, offline: true });
      if (msg.type === "stream") send({ id: msg.id, event: { kind: "done" } });
    }
  });
});

// "/settings" in Pair's input: only an extension page can open the options page.
chrome.runtime.onMessage.addListener((m) => { if (m && m.type === "options") chrome.runtime.openOptionsPage(); });

// Alt+K (changeable at chrome://extensions/shortcuts) reaches the page even while Monaco has the keyboard.
chrome.commands.onCommand.addListener(async (name) => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab && tab.id != null) chrome.tabs.sendMessage(tab.id, { type: "command", name }).catch(() => {});
});


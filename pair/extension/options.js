const DEFAULTS = { port: 8765, proactive: "gentle", inline: true };
const $ = (id) => document.getElementById(id);

async function status(port) {
  const box = $("status"), text = $("status-text");
  try {
    const r = await fetch(`http://127.0.0.1:${port}/api/pair/ping`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || r.status);
    if (j.signed_in === false) {
      box.dataset.tone = "warn";
      text.innerHTML = "<b>Claude Code is signed out.</b> Run <code>claude auth login</code> in a terminal.";
    } else {
      box.dataset.tone = "good";
      text.innerHTML = "<b>Connected.</b> Mock Room running, Claude Code signed in.";
    }
  } catch (_) {
    box.dataset.tone = "warn";
    text.innerHTML = `<b>Nothing on port ${port}.</b> If the Mock Room doesn't start by itself, run once: <code>systemctl --user enable --now mockroom.socket</code>`;
  }
}

chrome.storage.sync.get(DEFAULTS, (v) => {
  for (const r of document.querySelectorAll('input[name="proactive"]')) {
    r.checked = r.value === v.proactive;
    r.onchange = () => chrome.storage.sync.set({ proactive: r.value });
  }
  $("inline").checked = !!v.inline;
  $("inline").onchange = () => chrome.storage.sync.set({ inline: $("inline").checked });
  $("port").value = v.port;
  $("port").onchange = () => {
    const p = parseInt($("port").value, 10);
    if (p >= 1024 && p <= 65535) { chrome.storage.sync.set({ port: p }); status(p); }
  };
  status(v.port);
});
$("shortcuts").onclick = () => chrome.tabs.create({ url: "chrome://extensions/shortcuts" });

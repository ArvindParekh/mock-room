// Pair's styles, inside the extension's shadow root so LeetCode's CSS and Pair's never touch.
//
// A precise dark panel in the manner of Raycast or Linear: Geist and Geist Mono, hairlines instead of boxes, and
// one accent color that follows Pair's state (blue watching, violet thinking, amber answering, mint when the user
// passes). That accent tints everything that belongs to Pair right now: the launcher's light, the line of light on
// the panel's top edge (it runs while Pair thinks), the hint ladder, inline code, the focused input. Pair stays dark
// on LeetCode's light theme too, like a command bar.
const PAIR_CSS = `
:host { all: initial; }
* { box-sizing: border-box; }
.pair {
  --bg: rgba(13, 13, 18, 0.965); --bg-2: #09090d; --raise: rgba(255, 255, 255, 0.04); --raise-2: rgba(255, 255, 255, 0.07);
  --hair: rgba(255, 255, 255, 0.075); --hair-2: rgba(255, 255, 255, 0.13);
  --text: #eeeef3; --text-2: #a7a7b4; --text-3: #6f6f7c;
  --mint: #3fe0ae; --amber: #ffa35c; --rose: #ff6b7a;
  --accent: #8da2ff; --accent-rgb: 141, 162, 255;
  /* The state color lights only what says what Pair is doing; code and focus keep one steady blue. */
  --ice-rgb: 141, 162, 255;
  --ease: cubic-bezier(0.32, 0.72, 0, 1); --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --mono: "Geist Mono", "GeistMono Nerd Font Mono", ui-monospace, "SF Mono", Menlo, monospace;
  position: fixed; right: 18px; bottom: 18px; z-index: 2147483000; width: 0; height: 0;
  font: 400 13.5px/1.6 "Geist", ui-sans-serif, system-ui, -apple-system, sans-serif; letter-spacing: -0.006em; color: var(--text);
  -webkit-font-smoothing: antialiased; font-feature-settings: "ss01", "cv11";
  --c1: #2b3cff; --c2: #5d8bff; --c3: #b9e3ff; --glow: rgba(93, 139, 255, 0.55);
}
/* NeetCode keeps Run and Submit in the bottom-right corner, where the orb sits on LeetCode: lift it above that bar. */
.pair[data-site="neetcode"] { bottom: 68px; }
.pair[data-state="thinking"] { --accent: #b48cff; --accent-rgb: 180, 140, 255; --c1: #4b2bff; --c2: #a35bff; --c3: #ff9be6; --glow: rgba(167, 123, 255, 0.6); --spin: 2.2s; }
.pair[data-state="speaking"] { --accent: #ffa35c; --accent-rgb: 255, 163, 92; --c1: #ff4d5e; --c2: #ff8a3d; --c3: #ffd98a; --glow: rgba(255, 154, 77, 0.6); --spin: 4s; }
.pair[data-state="success"] { --accent: #3fe0ae; --accent-rgb: 63, 224, 174; --c1: #00a88a; --c2: #2fe0a8; --c3: #c8ffe9; --glow: rgba(52, 227, 172, 0.6); }
.pair[data-state="off"] { --accent: #8b8b98; --accent-rgb: 139, 139, 152; --c1: #2a2a33; --c2: #55555f; --c3: #9a9aa6; --glow: rgba(0, 0, 0, 0); --spin: 0s; }
code, pre, kbd { font-family: var(--mono); font-feature-settings: "liga" 0, "calt" 0; }
button { font: inherit; color: inherit; letter-spacing: inherit; }
::selection { background: rgba(var(--ice-rgb), 0.32); }
:focus-visible { outline: 1.5px solid rgba(var(--ice-rgb), 0.85); outline-offset: 2px; }

/* ---- keycaps: every shortcut is shown where it's used ---- */
kbd { display: inline-flex; align-items: center; justify-content: center; min-width: 17px; height: 17px; padding: 0 4px; border-radius: 4px;
  font-size: 10.5px; font-weight: 500; line-height: 1; color: var(--text-2); background: rgba(255, 255, 255, 0.06);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.07), inset 0 -1px 0 rgba(255, 255, 255, 0.05); }

/* ---- the launcher ---- */
.orb { position: absolute; right: 0; bottom: 0; width: 38px; height: 38px; padding: 0; border: 0; border-radius: 50%;
  cursor: pointer; background: transparent; touch-action: none; transition: transform 220ms var(--ease-out); }
.orb:hover { transform: scale(1.07); }
.orb:active { transform: scale(0.94); transition-duration: 80ms; }
.orb .light { position: absolute; inset: 0; border-radius: 50%; overflow: hidden;
  background: radial-gradient(circle at 36% 32%, var(--c3) 0%, var(--c2) 34%, var(--c1) 72%, #0b0b14 100%);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.12) inset, 0 6px 22px -6px var(--glow), 0 0 18px -6px var(--glow);
  transition: box-shadow 500ms var(--ease), opacity 300ms ease; }
.orb .light::after { content: ""; position: absolute; inset: -30%;
  background: conic-gradient(from 0deg, transparent 0 40%, rgba(255, 255, 255, 0.3) 50%, transparent 60% 100%);
  mix-blend-mode: soft-light; animation: spin var(--spin, 9s) linear infinite; }
.pair[data-state="idle"] .orb .light { opacity: 0.85; }
.pair[data-state="off"] .orb .light::after { animation: none; opacity: 0; }
.orb .dot { position: absolute; top: -1px; right: -1px; width: 10px; height: 10px; border-radius: 50%; background: var(--amber);
  box-shadow: 0 0 0 2px #0d0d12, 0 0 10px var(--amber); transform: scale(0); transition: transform 260ms var(--ease-out); }
.pair[data-unread] .orb .dot { transform: scale(1); }
.orb-tip { position: absolute; right: 48px; bottom: 9px; display: inline-flex; align-items: center; gap: 6px; padding: 4px 6px 4px 9px;
  border-radius: 8px; white-space: nowrap; font-size: 12px; color: var(--text-2); background: var(--bg);
  box-shadow: inset 0 0 0 1px var(--hair), 0 8px 24px rgba(0, 0, 0, 0.4); opacity: 0; transform: translateX(4px);
  transition: opacity 140ms ease, transform 160ms var(--ease-out); pointer-events: none; }
.orb:hover + .orb-tip, .orb:focus-visible + .orb-tip { opacity: 1; transform: none; transition-delay: 350ms; }
.pair[data-open] .orb-tip { display: none; }
@keyframes spin { to { transform: rotate(360deg); } }

/* ---- the first-run tip ---- */
.tip { position: absolute; right: 50px; bottom: 4px; width: max-content; max-width: 280px; padding: 9px 12px; border-radius: 10px;
  background: var(--bg); box-shadow: inset 0 0 0 1px var(--hair), 0 12px 32px rgba(0, 0, 0, 0.45); color: var(--text-2);
  font-size: 12.5px; line-height: 1.5; opacity: 0; transform: translateX(6px); pointer-events: none;
  transition: opacity 300ms var(--ease), transform 300ms var(--ease); }
.tip.show { opacity: 1; transform: none; }
.tip code { padding: 0.08em 0.38em; border-radius: 5px; font-size: 0.92em; color: #dfe4ff; background: rgba(var(--ice-rgb), 0.12); }

/* ---- the panel ---- */
.card { position: absolute; right: 0; bottom: 50px; width: min(440px, calc(100vw - 36px)); max-height: min(74vh, 700px);
  display: flex; flex-direction: column; border-radius: 14px; background: var(--bg); overflow: hidden;
  box-shadow: inset 0 0 0 1px var(--hair), 0 0 0 0.5px rgba(0, 0, 0, 0.6), 0 24px 70px -14px rgba(0, 0, 0, 0.7),
    0 0 90px -40px rgba(var(--accent-rgb), 0.55);
  backdrop-filter: blur(20px) saturate(150%); -webkit-backdrop-filter: blur(20px) saturate(150%);
  transform-origin: 100% 100%; transition: opacity 140ms var(--ease-out), transform 180ms var(--ease-out), width 260ms var(--ease), box-shadow 500ms var(--ease); }
.card[hidden] { display: flex; opacity: 0; transform: translateY(6px) scale(0.985); pointer-events: none; visibility: hidden;
  transition: opacity 110ms ease, transform 140ms ease, visibility 0s 140ms; }
.card.wide { width: min(640px, calc(100vw - 36px)); }
/* The line of light on the top edge: the state's color, and while Pair thinks, a highlight running along it. */
.card::before { content: ""; position: absolute; z-index: 2; top: 0; left: 0; right: 0; height: 1px; pointer-events: none;
  background: linear-gradient(90deg, transparent, rgba(var(--accent-rgb), 0.75) 30%, rgba(var(--accent-rgb), 0.75) 70%, transparent);
  opacity: 0.55; transition: opacity 400ms ease; }
.card::after { content: ""; position: absolute; z-index: 2; top: 0; left: 0; width: 38%; height: 1px; pointer-events: none; opacity: 0;
  background: linear-gradient(90deg, transparent, #fff 50%, transparent); }
.pair[data-state="thinking"] .card::before, .pair[data-state="speaking"] .card::before { opacity: 1; }
.pair[data-state="thinking"] .card::after { opacity: 0.85; animation: edge 1.15s var(--ease) infinite; }
@keyframes edge { from { transform: translateX(-100%); } to { transform: translateX(265%); } }

.head { display: flex; align-items: center; gap: 10px; height: 44px; flex-shrink: 0; padding: 0 8px 0 14px; border-bottom: 1px solid var(--hair); }
.state-dot { width: 7px; height: 7px; flex-shrink: 0; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px rgba(var(--accent-rgb), 0.8);
  transition: background-color 300ms ease, box-shadow 300ms ease; }
.pair[data-state="thinking"] .state-dot { animation: breathe 1s ease-in-out infinite alternate; }
@keyframes breathe { from { opacity: 0.45; } to { opacity: 1; } }
.head .name { font-weight: 600; font-size: 13px; letter-spacing: -0.01em; }
.head .title { flex: 1; min-width: 0; font-size: 12.5px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
/* Time on the problem and the hint ladder, beside the title. */
.head .stat { display: inline-flex; align-items: center; gap: 5px; height: 22px; flex-shrink: 0; padding: 0 7px; border: 0; border-radius: 6px;
  font: 500 11.5px var(--mono); color: var(--text-2); background: transparent; font-variant-numeric: tabular-nums; white-space: nowrap; }
.head .stat svg { width: 12px; height: 12px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; color: var(--text-3); }
/* Past the difficulty's target time. */
.head .time.over, .head .time.over svg { color: var(--amber); }
/* Stopped at an accepted submission: the solve time, held still and quieter until the user types again. */
.head .time.stopped { color: var(--mint, #5ee0b0); }
.head .time.stopped svg { color: inherit; }
.head button.stat { cursor: pointer; transition: background-color 120ms ease; }
.head button.stat:hover { background: var(--raise-2); }
.head button.stat:active { transform: scale(0.95); }
/* The hint ladder: four steps, the ones the user has used lit. */
.ladder { display: inline-flex; gap: 2px; align-items: center; }
.ladder i { width: 4px; height: 11px; border-radius: 1.5px; background: rgba(255, 255, 255, 0.12); transition: background-color 300ms ease, height 300ms var(--ease-out); }
.ladder i.on { background: var(--amber); box-shadow: 0 0 6px rgba(255, 163, 92, 0.45); }
.ladder i:nth-child(1) { height: 6px; } .ladder i:nth-child(2) { height: 8px; } .ladder i:nth-child(3) { height: 10px; } .ladder i:nth-child(4) { height: 12px; }
.icon { width: 28px; height: 28px; flex-shrink: 0; display: inline-flex; align-items: center; justify-content: center; border: 0; border-radius: 7px;
  background: transparent; color: var(--text-3); cursor: pointer; transition: background-color 120ms ease, color 120ms ease; }
.icon:hover { background: var(--raise-2); color: var(--text); }
.icon svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }

/* ---- the thread ---- */
.body { flex: 1; min-height: 0; overflow-y: auto; padding: 14px 16px 6px; overscroll-behavior: contain;
  scrollbar-width: thin; scrollbar-color: rgba(255, 255, 255, 0.12) transparent; }
.body:empty { display: none; }
.card.menu-open .body { display: block; }
.turn + .turn { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--hair); }
.turn { animation: rise 220ms var(--ease-out); }
@keyframes rise { from { opacity: 0; transform: translateY(4px); } }
.ask-line { display: flex; align-items: baseline; gap: 8px; margin: 0 0 9px; font-size: 13px; line-height: 1.5; color: var(--text-2); }
.ask-line b { font-weight: 500; color: var(--text); }
.ask-line.mine { display: block; }
.ask-line.mine .q { display: inline-block; max-width: 100%; padding: 6px 10px; border-radius: 9px 9px 9px 3px; font-size: 13px; color: var(--text);
  background: rgba(255, 255, 255, 0.055); box-shadow: inset 0 0 0 1px var(--hair); white-space: pre-wrap; }
.ask-line.mine .q b { font-weight: 450; }
.ask-line .q { min-width: 0; overflow-wrap: anywhere; }
.badge { display: inline-flex; align-items: center; gap: 5px; flex-shrink: 0; height: 20px; padding: 0 7px; border-radius: 5px;
  font-size: 11.5px; font-weight: 500; white-space: nowrap; color: rgb(var(--badge, var(--accent-rgb))); background: rgba(var(--badge, var(--accent-rgb)), 0.11);
  box-shadow: inset 0 0 0 1px rgba(var(--badge, var(--accent-rgb)), 0.18); transform: translateY(-1px); }
.badge.you { --badge: 167, 167, 180; }
.badge.hint { --badge: 255, 163, 92; }
.badge.fail { --badge: 255, 107, 122; }
.badge.nudge { --badge: 180, 140, 255; }
.badge.pass { --badge: 63, 224, 174; }

.answer { font-size: 13.5px; line-height: 1.65; color: var(--text); overflow-wrap: anywhere; }
.answer > :first-child { margin-top: 0; }
.answer .waiting { margin: 0; font-size: 12.5px; color: var(--text-3); }
.answer p { margin: 0 0 10px; }
.answer > :last-child, .answer p:last-child { margin-bottom: 0; }
.answer strong { font-weight: 600; color: #fff; }
.answer em { font-style: italic; color: #f4f4f8; }
.answer a { color: rgb(var(--ice-rgb)); text-decoration: none; border-bottom: 1px solid rgba(var(--ice-rgb), 0.35); }
.answer h3, .answer h4 { margin: 14px 0 6px; font-size: 13.5px; font-weight: 600; letter-spacing: -0.01em; color: #fff; }
.answer ul, .answer ol { margin: 2px 0 10px; padding-left: 0; list-style: none; }
.answer li { position: relative; margin: 4px 0; padding-left: 18px; }
.answer ul > li::before { content: ""; position: absolute; left: 5px; top: 0.68em; width: 4px; height: 4px; border-radius: 50%; background: var(--text-3); }
.answer ol { counter-reset: n; }
.answer ol > li { counter-increment: n; padding-left: 22px; }
.answer ol > li::before { content: counter(n); position: absolute; left: 0; top: 0; min-width: 15px; font: 500 11.5px/1.65 var(--mono);
  color: var(--text-3); font-variant-numeric: tabular-nums; }
.answer blockquote { margin: 0 0 10px; padding: 2px 0 2px 12px; border-left: 2px solid rgba(var(--ice-rgb), 0.45); color: var(--text-2); }
.answer hr { height: 1px; margin: 14px 0; border: 0; background: var(--hair); }
/* Inline code: tinted with the accent rather than a grey blob, and it wraps cleanly when it must. */
.answer code, .note code, .empty code { padding: 0.08em 0.38em; border-radius: 5px; font-size: 0.86em; line-height: 1; font-weight: 450; color: #dfe4ff;
  background: rgba(var(--ice-rgb), 0.1); box-shadow: inset 0 0 0 1px rgba(var(--ice-rgb), 0.17);
  -webkit-box-decoration-break: clone; box-decoration-break: clone; white-space: break-spaces; word-break: break-word; }
.answer .pending { display: inline-block; width: 7px; height: 15px; margin-left: 1px; vertical-align: -3px; border-radius: 2px;
  background: rgba(var(--accent-rgb), 0.9); animation: caret 1s steps(2) infinite; }
@keyframes caret { 50% { opacity: 0; } }
/* Before the first word: "Thinking", lit by a moving highlight, and how long it's been once it's a while. */
.answer .pending.thinking { display: inline-flex; align-items: center; gap: 8px; width: auto; height: auto; vertical-align: 0; background: none; animation: none;
  font-size: 13px; color: var(--text-3); }
.thinking .shimmer { background: linear-gradient(90deg, var(--text-3) 0%, var(--text-3) 35%, #fff 50%, var(--text-3) 65%, var(--text-3) 100%);
  background-size: 250% 100%; -webkit-background-clip: text; background-clip: text; color: transparent; animation: shimmer 1.4s linear infinite; }
.answer > * + .pending.thinking { display: flex; margin-top: 10px; }
.thinking .secs { font: 500 11.5px var(--mono); color: var(--text-3); font-variant-numeric: tabular-nums; }
@keyframes shimmer { from { background-position: 100% 0; } to { background-position: -150% 0; } }

/* Code blocks: what language, a copy button, a palette that matches the Mock Room's. */
.block { position: relative; margin: 8px 0 12px; border-radius: 10px; background: var(--bg-2); overflow: hidden;
  box-shadow: inset 0 0 0 1px var(--hair); }
.block-head { display: flex; align-items: center; height: 30px; padding: 0 6px 0 12px; border-bottom: 1px solid var(--hair); }
.block-head .lang { flex: 1; font: 500 11px var(--mono); color: var(--text-3); }
.block .copy { display: inline-flex; align-items: center; gap: 5px; height: 22px; padding: 0 7px; border: 0; border-radius: 6px;
  font-size: 11.5px; color: var(--text-3); background: transparent; cursor: pointer; transition: background-color 120ms ease, color 120ms ease; }
.block .copy:hover { color: var(--text); background: var(--raise-2); }
.block .copy svg { width: 12px; height: 12px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.block .copy.done { color: var(--mint); }
.block pre { margin: 0; padding: 10px 12px 11px; overflow-x: auto; font-size: 12.5px; line-height: 1.6; color: #e4e5ee; tab-size: 4;
  scrollbar-width: none; }
.block:hover pre { scrollbar-width: thin; scrollbar-color: rgba(255, 255, 255, 0.16) transparent; }
.block pre code { padding: 0; background: none; box-shadow: none; color: inherit; font-size: inherit; white-space: pre; }
.tok-k { color: #c9a7ff; } .tok-s { color: #8fe3be; } .tok-c { color: #6f6f7c; font-style: italic; }
.tok-n { color: #ffb98a; } .tok-b { color: #8fb4ff; } .tok-t { color: #f5d38b; }
.table-wrap { margin: 6px 0 12px; overflow-x: auto; border-radius: 9px; box-shadow: inset 0 0 0 1px var(--hair); }
.answer table { width: 100%; border-collapse: collapse; font-size: 12.5px; line-height: 1.45; }
.answer th { text-align: left; font-weight: 500; color: var(--text-2); padding: 7px 10px; background: var(--raise); }
.answer td { padding: 7px 10px; border-top: 1px solid var(--hair); vertical-align: top; }

.takeaway { display: flex; align-items: flex-start; gap: 9px; margin: 12px 0 2px; padding: 9px 11px; border-radius: 9px; font-size: 12.5px;
  line-height: 1.5; color: var(--text-2); background: rgba(63, 224, 174, 0.06); box-shadow: inset 0 0 0 1px rgba(63, 224, 174, 0.16); }
.takeaway svg { flex-shrink: 0; width: 14px; height: 14px; margin-top: 2px; fill: none; stroke: var(--mint); stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.takeaway b { display: block; font-weight: 500; color: #8ff0cc; font-size: 11.5px; }
.takeaway code { padding: 0.06em 0.34em; border-radius: 4px; font-size: 0.92em; color: #c9f5e4; background: rgba(63, 224, 174, 0.1); }
.note { margin: 0; font-size: 13px; line-height: 1.55; color: var(--text-2); }
.note.error { color: #ffc0c7; }
.note-box { display: flex; flex-direction: column; gap: 10px; padding: 2px 0 6px; }
.note-box .cmd { display: flex; align-items: center; gap: 8px; }
.note-box .cmd code { flex: 1; padding: 7px 10px; border-radius: 7px; white-space: nowrap; }

/* ---- the dock: actions, the input, the keys ---- */
.dock { flex-shrink: 0; position: relative; padding: 10px 10px 8px; border-top: 1px solid var(--hair); background: rgba(255, 255, 255, 0.012); }
.body:empty + .dock { border-top: 0; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 2px 9px; }
.chips:empty { display: none; }
.chip { display: inline-flex; align-items: center; gap: 7px; height: 28px; padding: 0 8px 0 10px; border: 0; border-radius: 7px;
  font-size: 12.5px; font-weight: 500; color: var(--text); background: var(--raise); box-shadow: inset 0 0 0 1px var(--hair); cursor: pointer;
  transition: background-color 100ms ease, box-shadow 100ms ease, transform 120ms var(--ease-out); }
.chip:hover { background: var(--raise-2); box-shadow: inset 0 0 0 1px var(--hair-2); }
.chip:active { transform: scale(0.97); transition-duration: 60ms; }
.chip:disabled { opacity: 0.4; cursor: default; }
.chip small { font-weight: 400; font-size: 11.5px; color: var(--text-3); }
.chip kbd { margin-right: -2px; }
.chip.primary { color: #0b0b10; background: var(--text); box-shadow: none; }
.chip.primary:hover { background: #fff; }
.chip.primary small { color: rgba(11, 11, 16, 0.55); }
.chip.primary kbd { color: rgba(11, 11, 16, 0.7); background: rgba(11, 11, 16, 0.08); box-shadow: none; }

.composer { display: flex; align-items: flex-end; gap: 8px; padding: 5px 5px 5px 12px; border-radius: 10px;
  background: var(--raise); box-shadow: inset 0 0 0 1px var(--hair); transition: box-shadow 140ms ease, background-color 140ms ease; }
.composer:focus-within { background: rgba(255, 255, 255, 0.05); box-shadow: inset 0 0 0 1px rgba(var(--ice-rgb), 0.45), 0 0 0 3px rgba(var(--ice-rgb), 0.09); }
.composer textarea { flex: 1; min-width: 0; resize: none; border: 0; outline: 0; padding: 5px 0; max-height: 140px; background: transparent;
  color: var(--text); font: inherit; font-size: 13.5px; line-height: 1.45; caret-color: rgb(var(--ice-rgb)); }
.composer textarea::placeholder { color: var(--text-3); }
.send { flex: none; width: 28px; height: 28px; border: 0; border-radius: 7px; display: inline-flex; align-items: center; justify-content: center;
  background: var(--text); color: #0b0b10; cursor: pointer; transition: transform 120ms var(--ease-out), opacity 120ms ease, background-color 120ms ease; }
.send:hover { background: #fff; }
.send:disabled { opacity: 0.22; cursor: default; }
.send:not(:disabled):active { transform: scale(0.92); }
.send svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.keyhints { display: flex; align-items: center; gap: 12px; padding: 8px 4px 0; font-size: 11.5px; color: var(--text-3); white-space: nowrap; overflow: hidden; }
.keyhints[hidden] { display: none; }
.keyhints span { display: inline-flex; align-items: center; gap: 5px; }
.keyhints .grow { flex: 1; }
.foot { padding: 0 4px 2px; font-size: 11.5px; color: var(--text-3); }
.foot:empty { display: none; }

/* The command menu: "/" in the input. */
.menu { position: absolute; left: 10px; right: 10px; bottom: calc(100% + 6px); padding: 5px; border-radius: 11px; background: #111117;
  box-shadow: inset 0 0 0 1px var(--hair-2), 0 16px 40px rgba(0, 0, 0, 0.6); animation: pop 130ms var(--ease-out); }
.menu[hidden] { display: none; }
@keyframes pop { from { opacity: 0; transform: translateY(4px) scale(0.99); } }
.menu .cmd { display: flex; align-items: center; gap: 10px; width: 100%; height: 34px; padding: 0 8px 0 10px; border: 0; border-radius: 7px; text-align: left;
  background: transparent; color: var(--text); cursor: pointer; }
.menu .cmd[aria-selected="true"] { background: var(--raise-2); }
.menu .cmd:disabled { opacity: 0.38; cursor: default; }
.menu .cmd .slash { width: 76px; flex-shrink: 0; font: 500 12.5px var(--mono); color: rgb(var(--ice-rgb)); }
.menu .cmd .desc { flex: 1; min-width: 0; font-size: 12.5px; color: var(--text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.menu .none { padding: 9px 10px; font-size: 12.5px; color: var(--text-3); }
.menu-foot { margin: 4px 0 0; padding: 8px 10px 4px; border-top: 1px solid var(--hair); font-size: 12px; color: var(--text-3); }
.menu-foot code { padding: 0.08em 0.38em; border-radius: 5px; font-size: 0.9em; color: #dfe4ff; background: rgba(var(--ice-rgb), 0.1); }

/* ---- logging an accepted solve ---- */
.log { padding: 2px 0 4px; }
.log .verdict { display: flex; align-items: center; gap: 10px; }
.log .verdict .tick { flex-shrink: 0; width: 26px; height: 26px; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%;
  background: rgba(63, 224, 174, 0.14); box-shadow: inset 0 0 0 1px rgba(63, 224, 174, 0.3); }
.log .verdict .tick svg { width: 14px; height: 14px; fill: none; stroke: var(--mint); stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
/* ---- drawings (draw.js): Pair's pictures, one fixed color per meaning, never the state accent ---- */
.draw { margin: 8px 0 12px; padding: 10px 12px 11px; border-radius: 10px; background: var(--bg-2); box-shadow: inset 0 0 0 1px var(--hair);
  --d-cur: 141, 162, 255; --d-next: 255, 163, 92; --d-bad: 255, 107, 122; --d-good: 63, 224, 174; }
.draw.drawing, .draw.broken { padding: 9px 12px; font-size: 12px; color: var(--text-3); }
.draw.drawing .shimmer { background: linear-gradient(90deg, var(--text-3) 0%, var(--text-3) 35%, #fff 50%, var(--text-3) 65%, var(--text-3) 100%);
  background-size: 250% 100%; -webkit-background-clip: text; background-clip: text; color: transparent; animation: shimmer 1.4s linear infinite; }
.draw-head { display: flex; align-items: center; gap: 8px; min-height: 22px; margin: -2px -4px 6px 0; }
.draw-title { flex: 1; min-width: 0; font-size: 12px; font-weight: 500; color: var(--text-2); }
.stepper { display: inline-flex; align-items: center; gap: 1px; }
.stepper .count { min-width: 40px; text-align: center; font: 500 11px var(--mono); font-variant-numeric: tabular-nums; color: var(--text-3); }
.stepper button { display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; padding: 0; border: 0;
  border-radius: 6px; background: transparent; color: var(--text-2); cursor: pointer; transition: background-color 120ms ease, color 120ms ease; }
.stepper button:hover:not(:disabled) { background: var(--raise-2); color: var(--text); }
.stepper button:disabled { opacity: 0.28; cursor: default; }
.stepper svg { width: 13px; height: 13px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
/* Every step is laid out at once in the same cell, so stepping never makes the panel jump. */
.draw .notes, .draw .frames { display: grid; }
.draw .notes > *, .draw .frames > * { grid-area: 1 / 1; }
.step-note { margin: 0 0 9px; font-size: 12.5px; line-height: 1.5; color: var(--text-2); visibility: hidden; opacity: 0; }
.frame { display: flex; flex-direction: column; gap: 12px; visibility: hidden; opacity: 0; }
.step-note.on, .frame.on { visibility: visible; opacity: 1; }
.draw[data-steps] .frames { cursor: pointer; }
.thing-label { margin-bottom: 4px; font: 500 10.5px var(--mono); color: var(--text-3); }
.pic { display: block; max-width: 100%; height: auto; overflow: visible; }
.pic text { font-family: var(--mono); font-size: 12px; fill: var(--text); text-anchor: middle; dominant-baseline: central; }
.pic .idx { font-size: 10px; fill: var(--text-3); }
.pic .l { text-anchor: start; }
.pic .halo { stroke: #09090d; stroke-width: 5; stroke-linecap: round; opacity: 0.9; }
.pic .name { font-size: 11px; font-weight: 500; fill: var(--text-3); }
.pic .cell { fill: rgba(255, 255, 255, 0.035); stroke: rgba(255, 255, 255, 0.14); stroke-width: 1; }
.pic .cell.t-cur { fill: rgba(var(--d-cur), 0.24); stroke: rgb(var(--d-cur)); }
.pic .cell.t-next { fill: rgba(var(--d-next), 0.1); stroke: rgb(var(--d-next)); stroke-dasharray: 3.5 2.5; }
.pic .cell.t-done { fill: rgba(255, 255, 255, 0.12); stroke: rgba(255, 255, 255, 0.24); }
.pic .cell.t-bad { fill: rgba(var(--d-bad), 0.24); stroke: rgb(var(--d-bad)); }
.pic .cell.t-good { fill: rgba(var(--d-good), 0.18); stroke: rgb(var(--d-good)); }
.pic .cell.t-dim { fill: transparent; stroke: rgba(255, 255, 255, 0.06); }
.pic .val.t-cur { fill: #fff; font-weight: 600; }
.pic .val.t-done { fill: var(--text-2); }
.pic .val.t-bad { fill: #ffd5da; font-weight: 600; }
.pic .val.t-good { fill: #d4fff0; }
.pic .val.t-dim { fill: var(--text-3); }
.pic .ring { fill: none; stroke: rgb(var(--d-cur)); stroke-width: 1.5; }
.pic .edge, .pic .stem { fill: none; stroke: rgba(255, 255, 255, 0.34); stroke-width: 1.3; }
.pic .stem { stroke: rgba(var(--d-cur), 0.7); }
.pic .head { fill: none; stroke: rgba(255, 255, 255, 0.5); stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.pic .head.t-cur, .pic .stem.t-cur, .pic .edge.t-cur { stroke: rgb(var(--d-cur)); }
.pic .head.t-next, .pic .stem.t-next, .pic .edge.t-next { stroke: rgb(var(--d-next)); }
.pic .head.t-bad, .pic .stem.t-bad, .pic .edge.t-bad { stroke: rgb(var(--d-bad)); }
.pic .head.t-good, .pic .stem.t-good, .pic .edge.t-good { stroke: rgb(var(--d-good)); }
.pic .head.t-done, .pic .edge.t-done { stroke: rgba(255, 255, 255, 0.55); }
.pic .head.t-dim, .pic .edge.t-dim { stroke: rgba(255, 255, 255, 0.12); }
.pic .edge.t-cur, .pic .edge.t-bad, .pic .edge.t-good, .pic .edge.t-next { stroke-width: 1.7; }
.pic .ptr { fill: rgba(var(--d-cur), 0.13); stroke: rgba(var(--d-cur), 0.5); }
.pic .ptr-t { font-size: 10.5px; font-weight: 500; fill: #c9d2ff; }
.pic .ptr.t-bad { fill: rgba(var(--d-bad), 0.14); stroke: rgba(var(--d-bad), 0.6); } .pic .ptr-t.t-bad { fill: #ffd0d6; }
.pic .ptr.t-good { fill: rgba(var(--d-good), 0.12); stroke: rgba(var(--d-good), 0.55); } .pic .ptr-t.t-good { fill: #c9fbe9; }
.pic .ptr.t-next { fill: rgba(var(--d-next), 0.12); stroke: rgba(var(--d-next), 0.55); } .pic .ptr-t.t-next { fill: #ffe0c7; }
.pic .span { fill: rgba(255, 255, 255, 0.02); stroke-width: 1.5; stroke-dasharray: none; }
.pic .span.t-cur { stroke: rgba(var(--d-cur), 0.75); } .pic .span.t-good { stroke: rgba(var(--d-good), 0.75); }
.pic .span.t-bad { stroke: rgba(var(--d-bad), 0.75); } .pic .span.t-next { stroke: rgba(var(--d-next), 0.75); }
.pic .span.t-done, .pic .span.t-dim { stroke: rgba(255, 255, 255, 0.3); }
.pic .badge { fill: rgb(var(--d-cur)); } .pic .badge.t-bad { fill: rgb(var(--d-bad)); } .pic .badge.t-good { fill: rgb(var(--d-good)); }
.pic .badge.t-next { fill: rgb(var(--d-next)); }
.pic .badge-t { font-size: 9.5px; font-weight: 700; fill: #0b0b10; }
.pic .wbox { fill: #09090d; stroke: rgba(255, 255, 255, 0.1); }
.pic .w { font-size: 10px; fill: var(--text-2); }
.pic .null { font-size: 12px; }
.draw .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 11px; font-size: 11.5px; color: var(--text-3); }
.draw .legend span { display: inline-flex; align-items: center; gap: 6px; }
.draw .legend span[hidden], .draw .legend[hidden] { display: none; }
.draw .sw { display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: rgba(255, 255, 255, 0.035); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.14); }
.draw .sw.t-cur { background: rgba(var(--d-cur), 0.24); box-shadow: inset 0 0 0 1px rgb(var(--d-cur)); }
.draw .sw.t-next { background: rgba(var(--d-next), 0.1); box-shadow: inset 0 0 0 1px rgb(var(--d-next)); }
.draw .sw.t-done { background: rgba(255, 255, 255, 0.12); box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.24); }
.draw .sw.t-bad { background: rgba(var(--d-bad), 0.24); box-shadow: inset 0 0 0 1px rgb(var(--d-bad)); }
.draw .sw.t-good { background: rgba(var(--d-good), 0.18); box-shadow: inset 0 0 0 1px rgb(var(--d-good)); }
.draw .sw.t-dim { background: transparent; box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.1); }

.log h4 { margin: 0; font-size: 15px; font-weight: 600; letter-spacing: -0.02em; }
.log p { margin: 8px 0 12px; font-size: 12.5px; color: var(--text-2); }
.log .row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.log .row .chip { height: auto; min-height: 54px; flex-direction: column; align-items: flex-start; justify-content: center; gap: 2px; padding: 8px 10px; position: relative; }
.log .row .chip kbd { position: absolute; top: 8px; right: 8px; }
.log .row .chip small { font-size: 11px; }
.log .row.done { display: flex; flex-wrap: wrap; }
.log .row.done .chip { min-height: 28px; flex-direction: row; align-items: center; }
.log .row.done .chip kbd { position: static; }

@media (prefers-reduced-motion: reduce) {
  .orb .light::after, .pair[data-state="thinking"] .card::after, .thinking .shimmer, .draw.drawing .shimmer, .state-dot { animation: none !important; }
  .card, .card[hidden], .tip, .turn, .menu { transition: none; animation: none; }
}
`;

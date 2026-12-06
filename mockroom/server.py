#!/usr/bin/env python3
"""Mock Room: a local voice interview room.

Chrome does the listening (Web Speech API) and the talking (speechSynthesis). This server keeps one headless
Claude Code process alive per interview, so each spoken turn costs one round trip on their own subscription (about
2 seconds to the first word) instead of a cold start. It also runs their Python, saves everything to
sessions/mocks/ in the app's folder, and has a second Claude pass score the transcript at the end.

Run: python3 mockroom/server.py --open ["?mode=frontend&unit=fe-async"]
     (starts the server if needed and opens the room in Google Chrome, optionally preset to a round)
"""
import base64
import collections
import csv
import datetime as dt
import importlib.util
import json
import math
import os
import queue
import random
import re
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import compat
compat.utf8_mode()  # before anything reads a file: Windows would otherwise decode the room's UTF-8 as cp1252
compat.extend_path()  # before backend.py looks for node and CLAUDE_CMD for claude

import backend
import bakeoff
import pair
import pyrun
import coach
import review
import solutions
import talk
import voice

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
STATIC = ROOM / "static"
PROMPTS = ROOM / "prompts"
# Overridable so a test server never writes rounds or the mock log into their real history.
SESSIONS = Path(os.environ.get("MOCKROOM_SESSIONS") or PREP / "sessions" / "mocks")
MOCKS_LOG = Path(os.environ.get("MOCKROOM_MOCKS_LOG") or PREP / "data" / "mocks.md")
# What the voice rounds know about you: fill these in (see profile/README.md). Coding rounds read none of it.
PROFILE = PREP / "profile"

PORT = int(os.environ.get("MOCKROOM_PORT", "8765"))
MODEL = os.environ.get("MOCKROOM_MODEL", "opus")
SCORER_MODEL = os.environ.get("MOCKROOM_SCORER_MODEL", "opus")
# A turn that produces nothing for this long means the interviewer process is stuck; it gets replaced.
TURN_TIMEOUT = 120
# Any web page the user visits could POST to localhost. The token lives only in the page this server serves, and the
# custom header forces a CORS preflight we never answer, so other sites can't start sessions or run code.


def room_token():
    """Kept for the login session, in their private runtime directory (tmpfs, cleared at logout), so a server that
    went idle and was started again by the socket, or was restarted, still accepts the tabs that were already open.
    Anything that can read the file already runs as them."""
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime or not os.path.isdir(runtime):
        return secrets.token_urlsafe(18)
    path = os.path.join(runtime, f"mockroom-{PORT}.token")
    try:
        with open(path) as f:
            saved = f.read().strip()
        if len(saved) >= 24:
            return saved
    except OSError:
        pass
    token = secrets.token_urlsafe(18)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(token)
    except OSError:
        pass  # unwritable: this run's token still works, it just won't outlive the process
    return token


TOKEN = room_token()

MODES = {
    "coding": {"name": "Coding", "minutes": 45, "surface": "code", "lang": "python"},
    "lld": {"name": "Low-level design", "minutes": 45, "surface": "code", "lang": "python"},
    "frontend": {"name": "Front-end (React)", "minutes": 45, "surface": "react", "lang": "jsx"},
    "backend": {"name": "Back end & full stack", "minutes": 45, "surface": "backend", "lang": "ts"},
    "design": {"name": "System design", "minutes": 45, "surface": "board"},
    "behavioral": {"name": "Behavioral", "minutes": 30, "surface": "voice"},
    "deepdive": {"name": "Résumé deep dive", "minutes": 30, "surface": "voice"},
    "fundamentals": {"name": "CS fundamentals", "minutes": 20, "surface": "voice"},
}

# Protocol drills (prompts/drill-*.md, scripts/protocol.py): a short part of a coding round, run out loud until it's
# automatic. An Opening is minutes 0 to 12 (understand, plan, ask to code); a Testing drill is minutes 32 to 40 (test
# finished code that has one bug). Each is a coding round with its own interviewer brief and its own scorer, graded
# move by move instead of on the rubric, so it never counts as a round in their mock history's verdicts.
DRILLS = {"opening": {"name": "Opening drill", "minutes": 12}, "testing": {"name": "Testing drill", "minutes": 12}}

# What each mode needs to know about them. Coding rounds get nothing personal on purpose: a real coding
# interviewer hasn't read their résumé closely either.
CONTEXT_FILES = {
    "behavioral": ["profile/stories.md", "profile/pitch.md", "profile/resume.md"],
    "deepdive": ["profile/resume.md", "profile/stories.md", "profile/projects.md"],
    "fundamentals": ["map/fundamentals.md", "profile/resume.md"],
    "design": ["map/system-design.md"],
    "lld": ["map/lld.md"],
    "frontend": ["map/frontend.md"],
    "backend": ["map/data.md"],
    "coding": [],
}
AREA_FILES = {
    "dsa": "dsa.md", "behavioral": "behavioral.md", "frontend": "frontend.md", "data": "data.md",
    "system-design": "system-design.md", "lld": "lld.md", "fundamentals": "fundamentals.md",
    "resume": "resume.md", "practical": "practical.md",
}

CLAUDE_FLAGS = ["--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
# Overridable so the room can be exercised against a stand-in that speaks the same stream-json.
CLAUDE = os.environ.get("MOCKROOM_CLAUDE", "claude")
CLAUDE_CMD = compat.command(CLAUDE)
# The in-page Neovim needs a pty, which Windows doesn't have, and nvim on PATH; otherwise the page's own editor
# (Monaco with Vim keys) is the only one offered.
NVIM_OK = not compat.WINDOWS and bool(__import__("shutil").which("nvim"))

sessions = {}
live_procs = set()  # every interviewer process, so shutdown can stop them all


def read(rel):
    p = PREP / rel
    text = p.read_text() if p.exists() else ""
    # The profile templates ship with instructions in an HTML comment; an untouched template tells the round nothing.
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def read_prompt(name):
    p = PROMPTS / name
    return p.read_text() if p.exists() else ""


def companies():
    d = PREP / "companies"
    return sorted(p.stem for p in d.glob("*.md") if not p.stem.startswith("_")) if d.exists() else []


# ---------- the learning map ----------

def map_rows():
    units = PREP / "map/units.tsv"
    if not units.exists():
        return []
    with units.open() as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def map_row(uid):
    return next((u for u in map_rows() if u["id"] == uid), None) if uid else None


def map_unit(uid):
    """The full text of a learning-map unit, or None. Lets a mock be the 'Prove it' check for that unit."""
    row = map_row(uid)
    if not row:
        return None
    text = read(f"map/{AREA_FILES.get(row['area'], '')}")
    m = re.search(rf"^## `{re.escape(uid)}`.*?(?=^## `|\Z)", text, re.S | re.M)
    return m.group(0).strip() if m else None


def prove_line(uid):
    unit = map_unit(uid) or ""
    m = re.search(r"\*\*Prove it:\*\*(.*?)(?=\n\*\*|\Z)", unit, re.S)
    return " ".join(m.group(1).split()) if m else ""


def unit_category(uid):
    """The problem-bank categories a coding-pattern unit covers (empty for other units)."""
    row = map_row(uid)
    return [c for c in (row or {}).get("category", "").split("|") if c]


# ---------- the prep scripts ----------
# The Today page shows exactly what /prep's own scripts compute, by calling the same functions, so the two can never
# disagree. Each is reloaded when its file changes: /prep tunes these scripts as it learns, and the room picks the
# change up without a restart.

_scripts = {}
LOG_LOCK = threading.Lock()  # one write to data/log.tsv at a time, so an undo always sees the row it's undoing


def script(name):
    path = PREP / "scripts" / f"{name}.py"
    mtime = path.stat().st_mtime
    cached = _scripts.get(name)
    if cached and cached[0] == mtime:
        return cached[1]
    # "prep_map", not "map": a module named after a builtin is asking for confusion.
    spec = importlib.util.spec_from_file_location(f"prep_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _scripts[name] = (mtime, mod)
    return mod


# ---------- speech-to-text hints ----------

VOCAB = json.loads((ROOM / "vocab.json").read_text())
MAX_KEYTERMS = 100  # AssemblyAI's cap; Deepgram's budget is smaller and is trimmed in the browser


def distinctive_terms(text):
    """Technical names in free text: `code spans`, acronyms, CamelCase and words with digits (RFC-9110, HTTP/2)."""
    # A code span is a term only if it looks like a name (useEffect, HTTP/2, sync.Cond is code, "while" is English).
    terms = [t for t in re.findall(r"`([^`\n]{2,40})`", text)
             if re.search(r"[A-Z0-9 ]", t) and not re.search(r"[.]\w|^-", t)]
    terms += re.findall(r"\b[A-Z]{3,6}s?\b", text)
    terms += re.findall(r"\b[A-Za-z]+(?:[A-Z][a-z0-9]+)+\b", text)
    terms += re.findall(r"\b[A-Za-z]+[-/]?\d+(?:\.\d+)?\b", text)
    return terms


def keyterms(s):
    """Words the speech-to-text engine should expect in this round, most specific first."""
    out = []
    unit = map_unit(s.unit) or ""
    out += [t for t in distinctive_terms(unit) if t != s.unit]
    if s.problem:
        out.append(s.problem["name"])
    if s.company:
        out.append(s.company.capitalize())
    if s.mode in ("deepdive", "behavioral"):
        out += distinctive_terms(read("profile/resume.md"))
    out += VOCAB.get(s.mode, []) + VOCAB["common"]
    seen, result = set(), []
    for t in out:
        t = " ".join(t.split())
        # Code spans can be whole expressions; keep only things a person would say as a term.
        if not t or len(t) > 50 or t.lower() in seen or re.search(r"[(){}\[\]=;]", t) and not t.startswith("O("):
            continue
        seen.add(t.lower())
        result.append(t)
    return result[:MAX_KEYTERMS]


# ---------- problem choice for coding mocks ----------

def covered_categories(bank, log):
    """The pattern categories a 'covered' mock may draw from, and where that list came from.

    First choice: categories the user has studied in this system (a logged attempt other than an old import, or a pattern
    unit marked learned or proved). Before any of that exists, the categories of problems the user imported as already
    seen, since the user has met those patterns before. Never the whole bank: a pattern the user hasn't studied yet (Advanced
    Graphs on day one) measures nothing but the gap.
    """
    category_of = {p["neetcode_slug"]: p["category"] for p in bank}
    studied = {category_of.get(r["slug"]) for r in log if r["result"] != "seen"}
    for u in map_rows():
        if u["status"] != "todo":
            studied.update(c for c in u.get("category", "").split("|") if c)
    studied.discard(None)
    if studied:
        return studied, "patterns studied in this system"
    # One or two old solves don't make a pattern familiar; most of its NeetCode 150 problems do.
    core = collections.Counter(p["category"] for p in bank if p.get("tier") in ("75", "150"))
    seen = collections.Counter(category_of.get(r["slug"]) for r in log)
    familiar = {c for c, n in seen.items() if c and n >= max(3, core[c] / 2)}
    return familiar, "patterns mostly solved before (imported history)"


def pick_coding_problem(scope, categories=None):
    """An unseen problem, so the mock measures solving and not memory. Returns (problem or None, source note).

    'covered' draws from covered_categories(); 'any' draws from the whole bank; `categories` restricts it to one
    pattern (a map unit's proof check). Medium most of the time, Hard sometimes, like a real loop.
    """
    with (PREP / "data/problems.tsv").open() as f:
        bank = list(csv.DictReader(f, delimiter="\t"))
    log_path = PREP / "data/log.tsv"
    log = list(csv.DictReader(log_path.open(), delimiter="\t")) if log_path.exists() else []
    attempted = {r["slug"] for r in log}
    # The NeetCode 250 only: the practice bank ("plus") has its own page, and a mock's answer key and solution link
    # assume a NeetCode problem.
    pool = [p for p in bank if p["neetcode_slug"] not in attempted and p["difficulty"] != "Easy" and p["tier"] != "plus"]
    if categories:
        pool, source = [p for p in pool if p["category"] in categories], "the unit's pattern: " + ", ".join(categories)
    elif scope == "covered":
        allowed, why = covered_categories(bank, log)
        pool, source = [p for p in pool if p["category"] in allowed], f"{why}: {', '.join(sorted(allowed))}"
    else:
        source = "the whole bank"
    if not pool:
        return None, source
    hard = [p for p in pool if p["difficulty"] == "Hard"]
    medium = [p for p in pool if p["difficulty"] == "Medium"]
    group = hard if hard and (random.random() < 0.2 or not medium) else medium
    return random.choice(group), source


# ---------- the interviewer process ----------

class ToolNote(str):
    """What turn() yields, in place of text, when the model starts using a tool (Pair running some code)."""
    tool = ""


class TurnTimeout(Exception):
    pass


class Interviewer:
    """One long-lived `claude -p` in stream-json mode. Turns are serialized by a lock.

    A reader thread moves stdout lines into a queue, so a turn can wait with a deadline, and a turn whose browser
    went away can still be drained to its end; otherwise the next turn would read the previous reply's tail.
    """

    def __init__(self, system_prompt_path, log_path, model=None, extra=()):
        cmd = [*CLAUDE_CMD, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
               "--include-partial-messages", "--model", model or MODEL, *CLAUDE_FLAGS, *extra,
               "--system-prompt-file", str(system_prompt_path)]
        self.err = open(log_path, "a")
        # The child exits on its own when its stdin closes, which also happens if this server is killed.
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                                     text=True, bufsize=1, cwd=tempfile.gettempdir())
        live_procs.add(self.proc)
        self.lines = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        self.lock = threading.Lock()

    def _pump(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def turn(self, text):
        """Yield text deltas for one turn, then return. Raises TurnTimeout or RuntimeError."""
        try:
            self.proc.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            raise RuntimeError("the interviewer process has exited")
        said = False
        while True:
            try:
                line = self.lines.get(timeout=TURN_TIMEOUT)
            except queue.Empty:
                raise TurnTimeout()
            if line is None:
                raise RuntimeError("the interviewer process exited; see interviewer.log in the session folder")
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("type") == "stream_event":
                ev = d.get("event", {})
                if ev.get("type") == "content_block_start":
                    block = ev.get("content_block", {})
                    if block.get("type") == "tool_use":
                        note = ToolNote("")
                        note.tool = block.get("name", "")
                        yield note
                    elif block.get("type") == "text" and said:
                        yield "\n\n"  # text after a tool call starts a new paragraph, not the end of the last one
                elif ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                    said = True
                    yield ev["delta"]["text"]
            elif d.get("type") == "result":
                if d.get("is_error"):
                    raise RuntimeError(d.get("result") or "interviewer error")
                return

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
        live_procs.discard(self.proc)
        self.err.close()


pair.configure(lambda prompt, log: Interviewer(prompt, log, model=pair.MODEL, extra=["--effort", pair.EFFORT, *pair.tool_flags()]))
talk.configure(lambda prompt, log: Interviewer(prompt, log, model=talk.MODEL))


class TagStream:
    """Split the interviewer's streamed text into speech and tags, even when a tag straddles two chunks.

    <pad>..</pad> adds to the shared pad, <note>..</note> is a private scoring note, <request>..</request> sends an
    HTTP request to their server in a back-end round, <listen/> means stay quiet, <end/> ends the interview. Everything
    else is spoken. Tags are matched case- and space-tolerantly, and anything
    tag-shaped left in speech is dropped, because a stray "</listen>" read aloud breaks the illusion.
    """
    NAMES = ("pad", "note", "request", "listen", "end")
    BLOCKS = ("pad", "note", "request")
    TAG = re.compile(r"^<\s*(/?)\s*(pad|note|request|listen|end)\s*(/?)\s*>", re.I)
    PARTIAL = re.compile(r"^<\s*/?\s*([a-z]*)\s*/?\s*$", re.I)

    def __init__(self):
        self.buf = ""
        self.inside = None

    def feed(self, chunk):
        self.buf += chunk
        out = []
        while self.buf:
            if self.inside:
                m = re.search(rf"<\s*/\s*{self.inside}\s*>", self.buf, re.I)
                if not m:
                    break
                out.append((self.inside, self.buf[:m.start()].strip()))
                self.buf = self.buf[m.end():]
                self.inside = None
                continue
            i = self.buf.find("<")
            if i < 0:
                out.append(("say", self.buf))
                self.buf = ""
                break
            if i:
                out.append(("say", self.buf[:i]))
                self.buf = self.buf[i:]
            m = self.TAG.match(self.buf)
            if m:
                closing, name, selfclose = m.group(1), m.group(2).lower(), m.group(3)
                self.buf = self.buf[m.end():]
                if name in self.BLOCKS and not closing and not selfclose:
                    self.inside = name
                    out.append((name + "-open", ""))
                elif name in ("listen", "end") and not closing:
                    out.append((name, ""))
                continue  # a stray closing tag is dropped
            p = self.PARTIAL.match(self.buf)
            if p and len(self.buf) < 24 and any(n.startswith(p.group(1).lower()) for n in self.NAMES):
                break  # could still become a tag; wait for more text
            out.append(("say", "<"))
            self.buf = self.buf[1:]
        return [(k, v) for k, v in out if k != "say" or v]
    # feed() also yields ("note-open", "") and the like the moment such a block starts, so the page can stop waiting
    # for more speech while a long private note is still being written.

    def flush(self):
        rest, kind = self.buf, self.inside or "say"
        self.buf, self.inside = "", None
        if kind == "say" and self.PARTIAL.match(rest):
            return []  # an unfinished tag at the very end
        return [(kind, rest.strip() if kind != "say" else rest)] if rest.strip() else []


# ---------- sessions ----------

def fmt_t(seconds):
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


STARTERS = {
    "python": "# Ctrl+Shift+Enter runs this file.\n",
    "jsx": "// JSX or TSX. Imports aren't needed: React, its hooks and `api` are already in scope.\n"
           "function App() {\n  return (\n    <div className=\"p-4\">\n      Hello\n    </div>\n  );\n}\n",
}


class Session:
    def __init__(self, mode, company, minutes, topic, unit, problem_choice, editor="coderpad", retake=None, shape=None,
                 drill=None):
        self.id = secrets.token_hex(6)
        # A back-end round is an API alone, or the API and a React front end on it ("fullstack").
        self.shape = (shape if shape in ("api", "fullstack") else "api") if mode == "backend" else None
        self.retake = retake  # review.retake_brief() of the round this one gives again, or None
        self.mode, self.company, self.minutes = mode, company, minutes
        self.topic, self.unit, self.problem_choice = topic, unit, problem_choice
        self.started = self.last_activity = time.time()
        stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
        self.drill = drill if mode == "coding" and drill in DRILLS and not retake else None
        self.drill_case = self.drill_brief = None
        if self.drill:
            self.drill_case = script("protocol").pick_case(self.drill, recent=recent_drill_hunts())
            self.drill_brief = script("protocol").case_brief(self.drill_case) if self.drill_case else None
            if not self.drill_brief:
                raise BadRequest("No drill problems yet: protocol/edges/ is empty.")
        base = SESSIONS / f"{stamp}-{mode}{'-' + company if company else ''}{'-' + self.drill if self.drill else ''}"
        self.dir, n = base, 2
        while self.dir.exists():
            self.dir, n = Path(f"{base}-{n}"), n + 1
        self.dir.mkdir(parents=True)
        self.events = []
        self.pad = ""
        self.last = {}  # last snapshot sent, so unchanged code isn't resent every turn
        self.editor = editor if MODES[mode]["surface"] in ("code", "react", "backend") else None
        self.stubbed = False  # the editor got the pad's signature as its starting code (once, see pad_stub)
        self.term = None
        self.code_file = self.dir / {"react": "App.tsx", "backend": "server.ts"}.get(MODES[mode]["surface"], "solution.py")
        # Their server, running for real (backend.py), restarted from their files whenever they change.
        self.sandbox = backend.Sandbox(self.dir / "app") if mode == "backend" else None
        self.ex_seen = self.log_seen = 0  # requests and server log lines the interviewer has already been shown
        if self.sandbox:  # their editor starts from these, so until it reports in, so does their server
            self.sandbox.sync({n: backend.STARTERS[n] for n in self.file_names()})
        self.problem, self.problem_source = None, None
        self.recovering = False
        if retake:  # the same problem as that round, so nothing is picked
            self.problem = retake.get("problem")
        elif mode == "coding" and not self.drill and (problem_choice in ("covered", "any") or unit_category(unit)):
            self.problem, self.problem_source = pick_coding_problem(problem_choice, unit_category(unit))
        # What this round was, for going back over it later (review.py): the problem it drew, and what it retakes.
        (self.dir / "round.json").write_text(json.dumps({
            "mode": mode, "company": company, "minutes": minutes, "unit": unit, "topic": topic,
            "problem_choice": problem_choice, "problem": self.problem, "editor": self.editor, "shape": self.shape,
            "retake_of": retake["id"] if retake else None, "drill": self.drill, "drill_case": self.drill_case}, indent=1))
        self.prompt_path = self.dir / "system-prompt.md"
        self.prompt_path.write_text(self.system_prompt())
        self.interviewer = Interviewer(self.prompt_path, self.dir / "interviewer.log")
        self.ended = False

    def system_prompt(self):
        parts = [read_prompt("common.md"), read_prompt(f"{self.mode}.md")]
        parts.append(f"## This interview\n- Length: {self.minutes} minutes.\n- Company: "
                     f"{self.company or 'a strong tech company hiring new-grad engineers (no specific company)'}.")
        if self.drill:
            b = self.drill_brief
            parts.append(read_prompt(f"drill-{self.drill}.md"))
            parts.append("## The problem (private: put it on the pad in your own words, as step 1 says)\n"
                         f"{b['prompt']}\n\nThe function: `{b['signature']}`\n\nThe example to give: `{b['example']}`\n\n"
                         f"The kinds of edge case this input calls for (for your notes; never list them for the candidate): "
                         f"{', '.join(b['kinds'])}.")
            if b.get("bug"):
                parts.append("## The bug in the candidate's editor (private: never say it)\n"
                             f"The code in their editor breaks on {b['bug']['kind']}: {b['bug']['why']}\n\n"
                             f"```python\n{b['code']}```")
            return "\n\n".join(parts)
        if self.retake:
            parts.append(review.retake_interviewer_md(self.retake))
        elif self.mode == "coding":
            if self.problem:
                p = self.problem
                parts.append(f"- Problem: {p['name']} (LeetCode `{p['leetcode_slug']}`, {p['difficulty']}). "
                             "The candidate hasn't attempted it in their prep log. Never say its title or its category.")
            elif self.problem_source:
                parts.append(f"- Problem: choose an unseen Medium from {self.problem_source} (the bank ran out of "
                             "unattempted ones there). Not a famous one they have likely memorized. Never say its title "
                             "or its category.")
            elif self.problem_choice == "custom" and self.topic:
                parts.append(f"- Problem: {self.topic}. Never say its title or its category.")
            elif self.problem_choice == "company" and self.company:
                parts.append("- Problem: choose one that fits the company file below, at the difficulty that company's "
                             "reports describe for this round. Not a famous one they have likely memorized.")
            elif self.unit:
                parts.append("- Problem: choose one that tests what the unit below asks for, at the difficulty it "
                             "implies. Not a famous one they have likely memorized.")
            else:
                parts.append("- Problem: choose an unseen Medium typical of new-grad loops. Not a famous one.")
        elif self.topic:
            parts.append(f"- Topic or problem the candidate asked for: {self.topic}.")
        if self.mode == "backend":
            parts.append(backend_brief(self.shape))
        elif not self.unit:
            parts.append("- Topic: your choice, following the guidance for this round type.")
        unit = map_unit(self.unit)
        if unit:
            parts.append("## This round is the proof check for one unit of the candidate's learning map\n"
                         "Design the whole round to test exactly what the unit's 'Prove it' line asks, at the depth "
                         "its 'Stop here' line sets. Don't mention the unit or the map to them; just interview.\n\n"
                         + unit)
        if self.company:
            parts.append(f"## What's known about {self.company}'s interviews (from the candidate's notes)\n"
                         + read(f"companies/{self.company}.md"))
        for rel in CONTEXT_FILES.get(self.mode, []):
            body = read(rel)
            if body:
                label = "the candidate's résumé" if rel == "profile/resume.md" else rel
                parts.append(f"## Reference: {label}\n{body}")
        return "\n\n".join(parts)

    def log(self, who, text, **extra):
        e = {"t": round(time.time() - self.started, 1), "who": who, "text": text, **extra}
        self.events.append(e)
        with (self.dir / "events.jsonl").open("a") as f:
            f.write(json.dumps(e) + "\n")

    def lang_fence(self):
        return {"code": "python", "react": "jsx", "backend": "ts"}.get(MODES[self.mode]["surface"], "")

    def file_names(self):
        """A back-end round's files, the server first."""
        return ["server.ts", "App.tsx"] if self.shape == "fullstack" else ["server.ts"]

    def files(self):
        """The user's back-end files as Neovim last saved them."""
        out = {}
        for name in self.file_names():
            try:
                out[name] = (self.dir / name).read_text()
            except OSError:
                out[name] = ""
        out[self.file_names()[0]] = self.code()  # the editor's own file, read with code()'s care
        return out

    def compose(self, req):
        """Build the message the interviewer sees: elapsed time, what the user said, and whatever changed on screen."""
        elapsed = time.time() - self.started
        lines = [f"[t={fmt_t(elapsed)} of {self.minutes}:00]"]
        if self.recovering:
            # A replacement process knows nothing; give it the interview so far, as a person rejoining would recall.
            self.recovering = False
            lines.append("[event] The call dropped for a moment and you've rejoined. Continue the interview naturally "
                         "from where it was, without repeating yourself. Here is everything so far:\n"
                         + transcript_md(self))
        floor = floor_of(req)
        if floor:
            lines.append(FLOOR[floor[0]][0].format(heard=floor[1]))
        for kind, text in turn_parts(req):
            if kind == "event":
                lines.append(f"[event] {text}")
            else:
                lines.append(("The candidate typed: " if kind == "typed" else "The candidate said (speech-to-text): ") + text)
        if self.mode == "backend":
            lines += self.backend_news(req)
            req = {k: v for k, v in req.items() if k != "code"}
        elif self.term:
            req = {**req, "code": self.code()}
        for key, label in (("code", "The candidate's code"), ("board", "The candidate's whiteboard"), ("notes", "The candidate's notes on the board")):
            val = req.get(key)
            if isinstance(val, str) and val != self.last.get(key):
                self.last[key] = val
                body = val if val.strip() else "(empty)"
                fence = self.lang_fence() if key == "code" else ""
                lines.append(f"{label} (changed):\n```{fence}\n{body}\n```" if key == "code"
                             else f"{label} (changed):\n{body}")
        if req.get("run"):
            lines.append(f"The candidate ran their code. Output:\n```\n{str(req['run'])[:4000]}\n```")
        if req.get("preview_error"):
            lines.append(f"The candidate's preview shows an error: {str(req['preview_error'])[:1000]}")
        return "\n".join(lines)

    def backend_news(self, req):
        """What changed in a back-end round since the interviewer last looked: their files, the requests sent to their
        server (theirs and the interviewer's own) with their responses, and what their server printed."""
        files = self.files() if self.term else req.get("files")
        out = []
        if isinstance(files, dict):
            self.sandbox.sync(files)
            for name in self.file_names():
                text = files.get(name)
                if isinstance(text, str) and text != self.last.get("file:" + name):
                    self.last["file:" + name] = text
                    fence = "tsx" if name.endswith(".tsx") else "ts"
                    out.append(f"The candidate's {name} (changed):\n```{fence}\n{text if text.strip() else '(empty)'}\n```")
        state = self.sandbox.state(self.log_seen, self.ex_seen)
        if state["exchanges"]:
            self.ex_seen = state["exchanges"][-1]["n"]
            out.append("Requests to their server since you last looked:\n" + "\n".join(
                "- " + backend.summary(e) for e in state["exchanges"][-12:]))
        if state["log"]:
            self.log_seen = state["log"][-1]["n"]
            lines = [l["text"] for l in state["log"] if l["stream"] != "room" or "crash" in l["text"] or "isn't" in l["text"]]
            if lines:
                out.append("Their server's log (new lines):\n```\n" + "\n".join(lines[-30:])[-3000:] + "\n```")
        out.append(f"Their server is {state['status'].replace('_', ' ')}.")
        return out

    def code(self):
        """The user's code as last saved by the editor (Neovim saves as the user types).

        A save truncates the file and then writes it, so a read can land in between and see nothing. An empty read
        when there was code before is retried briefly rather than reported as "the user deleted everything".
        """
        for attempt in range(4):
            try:
                text = self.code_file.read_text()
            except OSError:
                text = ""
            if text.strip() or not (self.last.get("code") or "").strip():
                return text
            time.sleep(0.05)
        return text

    def pad_stub(self, text):
        """The first time the pad shows a Python signature, the editor starts from it, as LeetCode's does: in Neovim by
        writing the file (its rules reload a file that changes while the buffer is untouched), in the page's editor by
        the pad event carrying it. Only while the file is still the bare starter: nothing the user typed is replaced."""
        if self.stubbed or self.lang_fence() != "python":
            return ""
        # A Testing drill's editor starts from the almost-right solution the user's there to test, not an empty signature.
        stub = self.drill_brief["code"] if self.drill == "testing" else review.stub_from_pad(text)
        if not stub:
            return ""
        self.stubbed = True
        starter = STARTERS["python"]
        if self.editor == "nvim":
            try:
                if not self.code_file.exists() or self.code_file.read_text() == starter:
                    self.code_file.write_text(starter + stub)
            except OSError:
                pass
        return stub

    def start_terminal(self, cols, rows):
        if self.term and self.term.alive:
            self.term.resize(cols, rows)
            return
        if self.term:
            self.term.close()  # nvim exited (:wq); reap it before starting a fresh one on the same file
        if self.mode == "backend":
            for name in self.file_names():
                if not (self.dir / name).exists():
                    (self.dir / name).write_text(backend.STARTERS[name])
        elif not self.code_file.exists():
            self.code_file.write_text(STARTERS[MODES[self.mode]["lang"]])
        if self.code_file.suffix == ".tsx":
            for f in (ROOM / "nvim/react").iterdir():
                (self.dir / f.name).write_text(f.read_text())
        from terminal import Terminal  # POSIX only (a pty); NVIM_OK keeps Windows from getting here
        self.term = Terminal(self.code_file, cols, rows, [self.dir / n for n in self.file_names()[1:]])

    def restart_interviewer(self):
        self.log("event", "interviewer process restarted (stuck or crashed)")
        try:
            self.interviewer.proc.kill()
        except Exception:
            pass
        self.interviewer.close()
        self.interviewer = Interviewer(self.prompt_path, self.dir / "interviewer.log")
        self.recovering = True

    def end(self):
        if self.ended:
            return
        self.ended = True
        if self.term:
            self.last["code"] = self.code()
            if self.mode == "backend":
                self.last["files"] = self.files()
            self.term.close()
        if self.sandbox:
            self.sandbox.stop(quiet=True)
        self.interviewer.close()


def parse_request(text):
    """An interviewer's <request>: "METHOD /path", then optional "Header: value" lines, then a blank line or the body."""
    lines = (text or "").strip().splitlines()
    first = (lines[0] if lines else "GET /").split(None, 1)
    method, path = (first + ["/"])[:2] if len(first) > 1 else ("GET", first[0] if first else "/")
    headers, i = {}, 1
    while i < len(lines) and re.match(r"^[A-Za-z][\w-]*:\s", lines[i]):
        k, v = lines[i].split(":", 1)
        headers[k.strip()] = v.strip()
        i += 1
    body = "\n".join(lines[i:]).strip()
    return method.upper(), path.strip(), headers, body or None


def backend_brief(shape):
    """What a back-end round's interviewer needs to know about the setup: the shape, the runtime and the data."""
    schema = "\n".join(l for l in (ROOM / "backend/seed.sql").read_text().splitlines()
                       if not l.startswith(("INSERT", "--")) and l.strip())
    shape_line = ("Full stack: the candidate builds the API in server.ts and a React front end on it in App.tsx. The preview "
                  "renders App.tsx, and its fetch(\"/...\") and api.get(\"/...\") calls go to their server."
                  if shape == "fullstack" else "API only: the candidate builds the server in server.ts; there's no front end.")
    return (f"## This round's setup\n- Shape: {shape_line}\n- Runtime: their server.ts runs for real on Node 22 "
            "(TypeScript by type stripping) with Express 5, restarting whenever they save. They send requests to it "
            "from a Requests panel, and you see each request and response, plus what their server prints, as they "
            "happen.\n- Database: SQLite in memory via node:sqlite (`import { db } from \"./db.ts\"`; "
            "db.prepare(sql).get/all/run, db.exec), reset to this sample data on every restart. They may create "
            "tables of their own.\n```sql\n" + schema + "\n```\n"
            "Counts: 30 users, 50 products, 25 applications (ids 1000 to 1024).")


def turn_parts(req):
    """The (kind, text) pieces of one turn: usually one, several when things queued up while the interviewer spoke."""
    parts = req.get("parts") if req.get("kind") == "mixed" else [{"kind": req.get("kind", "speech"), "text": req.get("text")}]
    out = []
    for p in parts if isinstance(parts, list) else []:
        if isinstance(p, dict) and isinstance(p.get("text"), str) and p["text"].strip():
            kind = p.get("kind") if p.get("kind") in ("speech", "typed", "event") else "speech"
            out.append((kind, p["text"].strip()))
    return out


def spoken_from(req):
    """When the speech in this turn began (epoch seconds, from the page on this same machine), or None. Speech is
    logged when the transcriber finishes a sentence, which can be half a minute after the user started it."""
    if req.get("kind") == "mixed":
        parts = req.get("parts") if isinstance(req.get("parts"), list) else []
        froms = [p.get("from") for p in parts if isinstance(p, dict) and p.get("kind") == "speech"]
    else:
        froms = [req.get("from")] if req.get("kind") == "speech" else []
    froms = [f / 1000 for f in froms if isinstance(f, (int, float)) and not isinstance(f, bool) and f > 0]
    return min(froms) if froms else None


# Who had the floor when the interviewer stopped talking, as the page saw it (app.js, interruptInterviewer and
# holdReply): what the interviewer is told, and what the transcript says, for the scorer. The timing of a call
# (their next sentence starting just as the reply arrives) isn't their manners, and neither text may suggest it is.
FLOOR = {
    "held": ("[Room: none of your last reply was said aloud. The candidate was still talking, or started again, before you "
             "began, so you held back; they haven't heard any of it. Respond to what they say now, and say whatever from "
             "that reply still matters.]",
             "The interviewer's last reply was never said aloud: the candidate was still talking when it was ready, so it "
             "held back. The candidate didn't hear it."),
    "overlap": ("[Room: you and the candidate started talking at the same moment, so you stopped after \"{heard}\" and they "
                "didn't hear the rest. They weren't cutting you off; they were carrying on their own thought.]",
                "The candidate and the interviewer started talking at the same moment. The interviewer stopped after "
                "\"{heard}\"; the candidate didn't hear the rest. This is call timing, not an interruption."),
    "barge": ("[Room: the candidate spoke up while you were talking, so you stopped after \"{heard}\" and they didn't "
              "hear the rest.]",
              "The candidate spoke up while the interviewer was talking. The interviewer stopped after \"{heard}\"; "
              "the candidate didn't hear the rest."),
}


def floor_of(req):
    """(kind, words the interviewer had got out) from the page's floor report, or None."""
    f = req.get("floor")
    if not isinstance(f, dict) or f.get("kind") not in FLOOR:
        return None
    heard = " ".join(str(f.get("heard") or "").split())[-300:].replace('"', "'")
    return ("held" if f["kind"] != "held" and not heard else f["kind"]), heard


def header_lines(s):
    out = [f"- Round: {MODES[s.mode]['name']}, {s.minutes} min planned, {fmt_t(time.time() - s.started)} actual",
           f"- Company: {s.company or 'none'}"]
    if s.drill:
        out.append(f"- Drill: {DRILLS[s.drill]['name']} on {s.drill_brief['title']} (protocol/edges/{s.drill_brief['hunt']}.py)")
    if s.unit:
        out.append(f"- Proving map unit: `{s.unit}`. Its check: {prove_line(s.unit)}")
    if s.problem:
        out.append(f"- Problem (hidden during the mock): {s.problem['name']} ({s.problem['difficulty']}, "
                   f"{s.problem['category']})")
    if s.retake:
        out.append(f"- Retake of the {s.retake['date']} round `{s.retake['id']}` (same problem)")
    if s.problem_source:
        out.append(f"- Problem drawn from: {s.problem_source}")
    elif s.topic:
        out.append(f"- Topic: {s.topic}")
    return out


def transcript_md(s, status=None):
    out = [f"# {MODES[s.mode]['name']} mock, {s.dir.name}", "", *header_lines(s)]
    if status:
        out.append(f"- Status: {status}")
    out.append("")
    if s.pad:
        out.append("## Pad\n" + s.pad + "\n")
    out.append("## Transcript")
    for e in s.events:
        who = {"candidate": "Candidate", "interviewer": "Interviewer", "event": "(event)", "note": "(private note)",
               "pad": "(pad)", "run": "(ran code)", "typed": "Candidate (typed)", "http": "(request)",
               "room": "(room)"}.get(e["who"], e["who"])
        when = fmt_t(e["t"])
        if isinstance(e.get("t0"), (int, float)) and e["t"] - e["t0"] >= 3:
            when = f"{fmt_t(e['t0'])}–{when}"
        out.append(f"- [{when}] **{who}:** {e['text']}")
    if isinstance(s.last.get("files"), dict):
        for name, text in s.last["files"].items():
            out.append(f"\n## Final {name}\n```\n{text}\n```")
    for key in ("code", "board", "notes"):
        if s.last.get(key) and not (key == "code" and s.last.get("files")):
            out.append(f"\n## Final {key}\n```\n{s.last[key]}\n```")
    return "\n".join(out)


def retire(s, why):
    """Close a session that won't be ended properly (tab closed, server stopped), keeping its transcript."""
    sessions.pop(s.id, None)
    if s.ended:
        return
    s.log("event", why)
    s.end()
    (s.dir / "transcript.md").write_text(transcript_md(s, status=f"{why}; not scored"))


# ---------- scoring ----------

MIN_SCORED_MINUTES = 8
MIN_SCORED_ANSWERS = 4


def too_short(s):
    """Why a round is too short to score, or "" if it's long enough."""
    minutes = (time.time() - s.started) / 60
    answers = sum(1 for e in s.events if e["who"] in ("candidate", "typed"))
    if s.drill:  # a drill is short by design; it needs only enough of them to grade
        return f"{fmt_t(minutes * 60)} of {s.minutes}:00" if minutes < 2 else (
            f"only {answers} answer{'s' if answers != 1 else ''}" if answers < 2 else "")
    if minutes < min(MIN_SCORED_MINUTES, s.minutes * 0.5):
        return f"{fmt_t(minutes * 60)} of {s.minutes}:00"
    if answers < MIN_SCORED_ANSWERS:
        return f"only {answers} answer{'s' if answers != 1 else ''}"
    return ""


# Scoring a round (prompts/scoring.md, with prompts/rubric.md):
# 1. An editor round's answer key is written first (review.py), and their final code is checked against it: the key's
#    requirement-by-requirement reading, and for Python the key's own tests run on their code. That check is what their
#    code does, settled before anyone judges it.
# 2. Several scorers read the round independently, in parallel. One reading of a 45-minute transcript can land a
#    point off on a dimension; the scorecard kept is the one closest to their per-dimension median, and it says how
#    far they agreed.
# 3. The verdict follows from the scores by the rubric's rule, so the same scores always get the same verdict.
SCORER_SAMPLES = max(1, int(os.environ.get("MOCKROOM_SCORER_SAMPLES", "3")))
KEY_WAIT = int(os.environ.get("MOCKROOM_KEY_WAIT", "420"))  # past this, the round is scored without its check


def rule_verdict(scores):
    """The verdict prompts/rubric.md's rule gives 1-to-4 scores, or None for a round scored another way."""
    vals = list((scores or {}).values())
    if len(vals) < 2 or not all(type(v) is int and 1 <= v <= 4 for v in vals):
        return None
    avg, low = sum(vals) / len(vals), min(vals)
    if low >= 3:
        return "Strong hire" if 2 * sum(v == 4 for v in vals) >= len(vals) else "Hire"
    if low == 1:
        return "Lean no hire" if avg >= 2.5 else "No hire"
    return "Lean hire" if avg >= 2.75 else "Lean no hire" if avg >= 2.25 else "No hire"


def scorer_prompt():
    return (PROMPTS / "scoring.md").read_text() + "\n\n" + (PROMPTS / "rubric.md").read_text()


def one_scorecard(payload, system=None):
    try:
        with compat.text_file(system or scorer_prompt()) as prompt:
            cmd = [*CLAUDE_CMD, "-p", "--output-format", "json", "--model", SCORER_MODEL, *CLAUDE_FLAGS,
                   "--system-prompt-file", prompt]
            r = subprocess.run(cmd, input=payload, capture_output=True, text=True, timeout=420, cwd=tempfile.gettempdir())
        out = json.loads(r.stdout).get("result", "") if r.stdout.strip() else ""
        return out or f"Scoring failed: {(r.stderr or 'no output').strip()[:300]}"
    except Exception as e:  # scoring failing must never lose the transcript, which is already saved
        return f"Scoring failed ({e})."


def card_json(text):
    try:
        m = re.search(r"```json\s*(\{.*?\})\s*```", text or "", re.S)
        out = json.loads(m.group(1)) if m else {}
        return out if isinstance(out, dict) else {}
    except json.JSONDecodeError:
        return {}


def consensus(cards):
    """The scorecard to keep, of several written independently: the one nearest their per-dimension median (ties
    go to one whose verdict follows the rule), with its verdict put right if it doesn't. Returns (card, report),
    where report records every reading, for the scorecard's agreement line and for checking the scorer."""
    read = [(c, card_json(c)) for c in cards]
    good = [(c, j) for c, j in read if isinstance(j.get("scores"), dict) and j["scores"]]
    if not good:
        return cards[0], {"samples": [], "agreement": None}
    norm = lambda j: {str(k).lower(): v for k, v in j["scores"].items()}
    dims = list(dict.fromkeys(k for _, j in good for k in norm(j)))
    median = {}
    for k in dims:
        vals = sorted(v for _, j in good if type(v := norm(j).get(k)) is int)
        if vals:
            median[k] = vals[(len(vals) - 1) // 2]

    def distance(j):
        sc = norm(j)
        return sum(abs(sc[k] - m) if type(sc.get(k)) is int else 2 for k, m in median.items())

    ranked = sorted(range(len(good)), key=lambda i: (distance(good[i][1]),
                                                     rule_verdict(good[i][1]["scores"]) not in (None, good[i][1].get("verdict")), i))
    card, j = good[ranked[0]]
    want = rule_verdict(j["scores"])
    if want and str(j.get("verdict", "")).lower() != want.lower():
        card = re.sub(r"^(\*\*Verdict:\*\*\s*)(Strong hire|Hire|Lean hire|Lean no hire|No hire)\b", lambda m: m.group(1) + want,
                      card, count=1, flags=re.M | re.I)
        card = re.sub(r'("verdict"\s*:\s*")[^"]*(")', lambda m: m.group(1) + want + m.group(2), card, count=1)
    agree = {k: [norm(jj).get(k) for _, jj in good] for k in median}
    report = {"samples": [{"verdict": jj.get("verdict"), "scores": jj.get("scores")} for _, jj in good],
              "chosen": ranked[0], "agreement": agree}
    if len(good) > 1:
        split = [f"{k} ({', '.join(str(v) for v in vs)})" for k, vs in agree.items() if len(set(vs)) > 1]
        line = ("**How it was scored:** "
                + (f"{len(good)} separate scorers, the same score on every dimension."
                   if not split else
                   f"{len(good)} separate scorers. They agreed on {len(agree) - len(split)} of {len(agree)} dimensions "
                   f"and split on {'; '.join(split)}. This is the scorecard nearest the median."))
        at = card.rfind("```json")
        card = card[:at].rstrip() + "\n\n" + line + "\n\n" + card[at:] if at >= 0 else card + "\n\n" + line
    return card, report


def objective_check(d):
    """An editor round's answer key, written now if it isn't yet, and their final code checked against it, as the
    scorer reads it; "" when there's no key in time."""
    review.start_answer(d)  # nothing to do when one is already written or being written
    deadline = time.time() + KEY_WAIT
    while d in review.WRITING and time.time() < deadline:
        time.sleep(1)
    try:
        return review.check_md(review.write_check(d))
    except Exception as e:  # the check is a help to the scorer, never a reason scoring fails
        print(f"objective check for {d.name}: {e}", file=sys.stderr)
        return ""


def score_round(d, md, unit=None, retake=None, editor=False):
    """Score one round from its transcript. Returns the scorecard; saves scoring.json with every scorer's reading."""
    check = objective_check(d) if editor else ""
    unit_part = ""
    if unit:
        unit_part = (f"\n\n## This round was the proof check for map unit `{unit}`\n{map_unit(unit)}\n\n"
                     "Say explicitly whether the unit's 'Prove it' standard was met.")
    retake_part = "\n\n" + review.retake_scorer_md(retake) if retake else ""
    payload = (f"{md}{unit_part}{retake_part}{chr(10) * 2 + check if check else ''}"
               f"\n\n## The learning map (unit ids you may recommend)\n{read('map/units.tsv')}")
    pool = [None] * SCORER_SAMPLES
    threads = [threading.Thread(target=lambda i=i: pool.__setitem__(i, one_scorecard(payload)), daemon=True)
               for i in range(SCORER_SAMPLES)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    card, report = consensus([c or "Scoring failed." for c in pool])
    if not card_json(card):
        card += f"\n\nThe transcript is saved in {d}; run `/prep debrief mock` on it."
    (d / "scoring.json").write_text(json.dumps({**report, "check": bool(check), "samples_asked": SCORER_SAMPLES,
                                                "model": SCORER_MODEL,
                                                "written": dt.datetime.now().isoformat(timespec="seconds")}, indent=1))
    return card


def save_round(s):
    """The round's transcript and final code, on disk. Returns the transcript the scorers read."""
    md = transcript_md(s)
    (s.dir / "transcript.md").write_text(md)
    if isinstance(s.last.get("files"), dict):
        for name, text in s.last["files"].items():
            if name in s.file_names():
                (s.dir / name).write_text(text)
    elif s.last.get("code"):
        (s.dir / ("solution.py" if s.lang_fence() == "python" else "App.jsx")).write_text(s.last["code"])
    return md


def score_drill(s, md):
    """A protocol drill, graded move by move (prompts/drill-scoring.md) by one scorer: the moves are facts about the
    record, not a judgment that several readings need to settle. A Testing drill's final code is run against the
    problem's full test list first, so whether the user fixed the bug is a fact too."""
    b = s.drill_brief
    code = review.final_code(s.dir) or (s.last.get("code") or "")
    parts = [f"## The drill\n{DRILLS[s.drill]['name']} on this problem:\n\n{b['prompt']}\n\nThe function: `{b['signature']}`\n"
             f"The kinds of edge case this input calls for: {', '.join(b['kinds'])}."]
    if b.get("bug"):
        parts.append(f"## The bug that was in their editor\nIt broke on {b['bug']['kind']}: {b['bug']['why']}")
        check = script("protocol").final_check(s.drill_case, code, run_capped)
        if check:
            parts.append(f"## Objective check of their final code\nIt passes {check['passed']} of {check['total']} tests of "
                         "the problem's full list." + ("" if not check["failing"] else " Still failing:\n"
                                                        + "\n".join(f"- `{f}`" for f in check["failing"])))
    parts.append(f"## Their editor at the end\n```python\n{code[:6000]}\n```")
    card = one_scorecard(f"{md}\n\n" + "\n\n".join(parts), (PROMPTS / "drill-scoring.md").read_text())
    if not card_json(card).get("moves"):
        card += f"\n\nThe transcript is saved in {s.dir}."
    return card


def score(s, md):
    if s.drill:
        result = score_drill(s, md)
        (s.dir / "scorecard.md").write_text(result)
        summary = card_json(result)
        # A drill isn't a round to debrief; /prep offers a debrief for any scored folder without this file.
        (s.dir / "debriefed").write_text("A protocol drill: graded move by move, nothing to debrief.\n")
        with MOCKS_LOG.open("a") as f:
            f.write(f"\n## {dt.date.today()} {DRILLS[s.drill]['name']} (Mock Room, voice)\n- Problem: {s.drill_brief['title']}"
                    f"\n- Moves: {summary.get('score', '?')} of {summary.get('of', '?')}. Fix first: {summary.get('fix_first', '-')}"
                    f"\n- Files: `{s.dir.relative_to(PREP) if s.dir.is_relative_to(PREP) else s.dir}/`\n")
        return result
    result = score_round(s.dir, md, s.unit, s.retake, editor=s.mode in review.EDITOR_MODES and bool(s.pad))
    (s.dir / "scorecard.md").write_text(result)
    summary = card_json(result)
    unit_line = ""
    s.map_update = sync_map(s, summary)
    if s.unit:
        passed = summary.get("unit_passed")
        unit_line = f"\n- Proving `{s.unit}`: {'passed' if passed is True else 'not passed' if passed is False else '?'}"
        u = s.map_update
        if u and u["from"] != u["to"]:
            unit_line += f" (the room set it {u['to']}, from {u['from']})"
    topic = (s.problem or {}).get("name") or s.topic or summary.get("topic") or "-"
    retake_line = f"\n- Retake of `{s.retake['id']}` (same problem)" if s.retake else ""
    with MOCKS_LOG.open("a") as f:
        f.write(f"\n## {dt.date.today()} {MODES[s.mode]['name']}{' (' + s.company + ')' if s.company else ''} "
                f"(Mock Room, voice)\n- Problem/topic: {topic}{unit_line}{retake_line}"
                f"\n- Verdict: {summary.get('verdict', '?')}. Scores: {json.dumps(summary.get('scores', {}))}"
                f"\n- Fix first: {summary.get('fix_first', '-')}\n- Files: `{s.dir.relative_to(PREP) if s.dir.is_relative_to(PREP) else s.dir}/`\n")
    return result


# ---------- home and history ----------
# What the home screen shows: the loops coming up (from map/loops.tsv), each with the round that best rehearses it,
# the rounds the user's done (read back from their saved files, so history survives restarts), and map progress.

# Folders are {date}-{time}-{mode}[-{company}][-{n}] (see Session); only digits, lowercase and hyphens, so a name from
# the page can never leave the sessions folder.
VERDICTS = {"strong hire", "hire", "lean hire", "lean no hire", "no hire"}
# Scoring takes two to four minutes, so it runs on its own thread and the page is free to go elsewhere meanwhile; it
# asks /api/session until the round says scored. SCORING holds the folders being scored now, with when each began
# (the page's clock); SCORED holds what only the scoring knows and the saved files don't: the map line, or the error.
SCORING = {}
SCORED = {}


def score_later(s, md):
    lesson = False
    try:
        try:
            score(s, md)
            SCORED[s.dir.name] = {"map_update": getattr(s, "map_update", None)}
        except Exception as e:
            print(f"scoring {s.dir.name}: {e!r}", file=sys.stderr)
            # score() saves the scorecard before it moves the map and logs the round: a failure after that keeps it.
            # Without one, say so on the round, or it would read as a round too short to score.
            if coach.verdict_of(s.dir) is None:
                (s.dir / "scorecard.md").write_text(f"## Scoring failed\n{e}\n\nThe transcript is saved in {s.dir}; "
                                                    "run `/prep debrief mock` on it.")
                SCORED[s.dir.name] = {"error": str(e)}
            else:
                SCORED[s.dir.name] = {"map_update": getattr(s, "map_update", None)}
        try:
            lesson = coach.eligible(s.dir) and coach.claim(s.dir)
        except Exception as e:  # no lesson is no reason to lose the scorecard
            print(f"coach {s.dir.name}: {e!r}", file=sys.stderr)
    finally:
        SCORING.pop(s.dir, None)
    # The answer key is written next, so the scorecard shows first and the key follows; then what their practice
    # changes because of the round (coach.py), which the report shows when it lands.
    if s.mode in review.EDITOR_MODES and s.pad and not s.drill:
        review.start_answer(s.dir)
    if lesson:
        coach.plan_now(s.dir, claimed=True)


SESSION_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})-(\d{6})-([a-z]+)(?:-[a-z0-9-]+)?")


def suggest_round(loop_id, what):
    """The mock that rehearses a loop: its format from the description, its company from the loop's id."""
    w = what.lower()
    mode = ("frontend" if "react" in w else "behavioral" if "behavioral" in w
            else "design" if "design" in w and "coding" not in w else "coding")
    company = (loop_id or "").split("-")[0]
    return {"mode": mode, "company": company if company in companies() else "",
            "editor": "coderpad" if "coderpad" in w else ""}


# The round that rehearses each kind of map unit (area in map/units.tsv).
AREA_MODE = {"dsa": "coding", "frontend": "frontend", "behavioral": "behavioral", "system-design": "design",
             "lld": "lld", "fundamentals": "fundamentals", "resume": "deepdive", "data": "design"}


def loop_readiness(loop_id, units):
    """How far the map's units for one loop have come, and the one to prove next.

    A unit /prep has taught but not yet proved ("learned") is the most useful round there is: proving it is what
    moves the map. The map's own order (priority, then file order) picks among several.
    """
    mine = [u for u in units if loop_id in (u.get("loops") or "").split(",")]
    learned = sorted((u for u in mine if u.get("status") == "learned" and AREA_MODE.get(u.get("area"))),
                     key=lambda u: u.get("priority") or "9")
    nxt = learned[0] if learned else None
    return {"total": len(mine), "proved": sum(1 for u in mine if u.get("status") == "proved"),
            "learned": len(learned),
            "prove": {"id": nxt["id"], "title": nxt["title"], "mode": AREA_MODE[nxt["area"]]} if nxt else None}


def upcoming_loops():
    p = PREP / "map/loops.tsv"
    if not p.exists():
        return []
    today = dt.date.today()
    with p.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    units = map_rows()
    out = []
    for r in rows:
        # A short or hand-edited row leaves None in the missing columns; skip what can't be shown.
        loop, name, what = r.get("loop") or "", r.get("name") or "", r.get("what") or ""
        try:
            day = dt.date.fromisoformat(r.get("date") or "")
        except ValueError:
            continue
        if loop and name and day >= today:
            ready = loop_readiness(loop, units)
            suggest = suggest_round(loop, what)
            if ready["prove"]:  # a learned unit beats a generic round: proving it is what moves the map
                suggest = {**suggest, "mode": ready["prove"]["mode"], "unit": ready["prove"]["id"],
                           "unit_title": ready["prove"]["title"]}
            out.append({"id": loop, "name": name, "date": day.isoformat(), "days": (day - today).days,
                        "firm": r.get("firm") or "", "what": what, "suggest": suggest, "ready": ready})
    return sorted(out, key=lambda x: x["date"])


def scorecard_summary(text):
    """The fenced json block the scorer ends with (prompts/scoring.md), or {}."""
    m = re.search(r"```json\s*(\{.*?\})\s*```", text or "", re.S)
    try:
        return json.loads(m.group(1)) if m else {}
    except json.JSONDecodeError:
        return {}


def session_info(d):
    m = SESSION_NAME.fullmatch(d.name)
    if not m or not d.is_dir() or m.group(3) not in MODES:
        return None
    read_text = lambda f: (d / f).read_text(errors="replace") if (d / f).exists() else ""
    transcript, card = read_text("transcript.md"), read_text("scorecard.md")
    rnd = re.search(r"^- Round: .*?, (\d+) min planned, ([\d:]+) actual", transcript, re.M)
    company = re.search(r"^- Company: (.+)$", transcript, re.M)
    summary = scorecard_summary(card)
    when = dt.datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d%H%M%S")
    verdict = summary.get("verdict")
    # Only the rubric's five verdicts count; a json that says "Not scored" (it happens) is not a verdict.
    verdict = verdict.strip() if isinstance(verdict, str) and verdict.strip().lower() in VERDICTS else None
    scores = summary.get("scores") if isinstance(summary.get("scores"), dict) else {}
    live = any(s.dir == d and not s.ended for s in list(sessions.values()))
    drill = review.meta(d).get("drill") if m.group(3) == "coding" else None
    if review.meta(d).get("real"):
        # A real interview /prep debriefed (scripts/real_round.py): their account, never a rubric score, so it's never
        # "scored", "failed" or "too short"; History lists it as what it was.
        return {"id": d.name, "mode": m.group(3), "at": when.isoformat(timespec="minutes"),
                "planned": int(rnd.group(1)) if rnd else None, "actual": rnd.group(2) if rnd else None,
                "company": "" if not company or company.group(1) == "none" else company.group(1),
                "scored": False, "failed": False, "live": False, "scoring": False, "verdict": None, "scores": {},
                "interrupted": False, "real": True, "real_name": review.meta(d).get("round_name") or "",
                "solved": bool(summary.get("solved")),
                "topic": summary.get("topic") if isinstance(summary.get("topic"), str) else None}
    if drill:  # graded move by move, so its "verdict" is how many moves it made, and it never has a rubric one
        moves = summary.get("moves") if isinstance(summary.get("moves"), list) else []
        return {"id": d.name, "mode": m.group(3), "at": when.isoformat(timespec="minutes"),
                "planned": int(rnd.group(1)) if rnd else None, "actual": rnd.group(2) if rnd else None,
                "company": "", "scored": bool(moves), "failed": bool(card) and not moves and d not in SCORING,
                "live": live, "scoring": d in SCORING, "verdict": None, "scores": {}, "interrupted": False,
                "drill": drill, "drill_name": DRILLS.get(drill, {}).get("name", "Drill"),
                "drill_score": [summary.get("score"), summary.get("of")] if moves else None,
                "topic": summary.get("topic") if isinstance(summary.get("topic"), str) else None}
    return {"id": d.name, "mode": m.group(3), "at": when.isoformat(timespec="minutes"),
            "planned": int(rnd.group(1)) if rnd else None, "actual": rnd.group(2) if rnd else None,
            "company": "" if not company or company.group(1) == "none" else company.group(1),
            # A scoring failure still writes scorecard.md; only a verdict means it was scored.
            "scored": bool(verdict),
            "failed": bool(card) and not verdict and d not in SCORING,
            "live": live, "scoring": d in SCORING, "verdict": verdict,
            # Ended to be scored (a round that wasn't says so in its Status line), but no scorecard and no scoring
            # now: the room stopped while it was being scored.
            "interrupted": bool(transcript) and not card and not live and d not in SCORING
                           and not re.search(r"^- Status: ", transcript, re.M),
            # Finite numbers only: NaN would make the whole response unparseable for the page.
            "scores": {k: v for k, v in scores.items()
                       if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)},
            "topic": summary.get("topic") if isinstance(summary.get("topic"), str) else None}


def recent_drill_hunts(n=6):
    """The problems the last few drills used (round.json's drill_case), so the next drill takes another one."""
    out = []
    for d in sorted(SESSIONS.glob("*-coding*-opening*"), reverse=True)[:n] + sorted(SESSIONS.glob("*-coding*-testing*"), reverse=True)[:n]:
        case = review.meta(d).get("drill_case") or {}
        if case.get("hunt"):
            out.append(case["hunt"])
    return out


def protocol_moves(limit=12):
    """How the protocol has gone in their last rounds and drills, move by move: {rounds, steps: [{id, label, done,
    seen}]}, in the protocol's order. A full round's moves are its lesson's (coach.py grades them from the
    transcript); a drill's are its scorecard's. A move counts as done only when the user made it themselves."""
    graded = []  # (when, [moves])
    for info in [i for i in recent_sessions() if i.get("drill") and i["scored"]][:limit]:
        card = scorecard_summary((SESSIONS / info["id"] / "scorecard.md").read_text(errors="replace"))
        graded.append((info["at"], card.get("moves") or []))
    try:
        for l in script("lessons").lessons().values():
            if l.get("protocol"):
                graded.append((l["at_dt"].isoformat(timespec="minutes"), l["protocol"]))
    except Exception as e:  # a half-written lessons file: the drills still count
        print(f"protocol: lessons: {e!r}", file=sys.stderr)
    graded = sorted(graded, key=lambda g: g[0], reverse=True)[:limit]
    order = list(coach.MOVES) + ["example", "waste", "target", "found", "traced", "fixed", "rerun"]
    agg = {}
    for _, moves in graded:
        for mv in moves:
            if isinstance(mv, dict) and mv.get("id"):
                a = agg.setdefault(mv["id"], {"id": mv["id"], "label": coach.MOVES.get(mv["id"]) or mv.get("label") or mv["id"],
                                              "done": 0, "seen": 0})
                a["seen"] += 1
                a["done"] += mv.get("status") == "done"
    steps = sorted(agg.values(), key=lambda a: order.index(a["id"]) if a["id"] in order else len(order))
    return {"rounds": len(graded) if steps else 0, "steps": steps}


def recent_sessions(limit=None):
    if not SESSIONS.exists():
        return []
    rows = []
    for d in sorted(SESSIONS.iterdir(), reverse=True):
        try:  # one odd folder (a bad date, unreadable files) mustn't take the whole list down
            info = session_info(d)
        except (ValueError, OSError) as e:
            print(f"history: skipping {d.name}: {e}", file=sys.stderr)
            continue
        if info:
            rows.append(info)
    return rows[:limit] if limit else rows


def bank_problem(name):
    """A problem from data/problems.tsv by its name, for rounds from before round.json recorded it."""
    try:
        with (PREP / "data/problems.tsv").open() as f:
            return next((p for p in csv.DictReader(f, delimiter="\t") if p["name"] == name), None)
    except OSError:
        return None


def review_json(d):
    """What the report needs to go back over a round: the problem, their code, the answer key, practice and retakes."""
    lang = review.lang_of(d)
    parts = review.pad_parts(d)
    m = review.meta(d)
    p = m.get("problem")
    if not p:
        hidden = re.search(r"^- Problem \(hidden during the mock\): (.+?) \(", (d / "transcript.md").read_text(errors="replace")
                           if (d / "transcript.md").exists() else "", re.M)
        p = bank_problem(hidden.group(1)) if hidden else None
    linked = lambda r: {"id": r.name, **{k: v for k, v in (session_info(r) or {}).items() if k in ("at", "verdict")}}
    original = review.round_dir(m.get("retake_of"))
    return {"lang": lang, "parts": parts, "code": review.final_code(d) if lang else "",
            "answer": review.answer_state(d) if lang else {"status": "none"},
            "practice": review.attempts(d) if lang else [],
            "problem": problem_json(p) if p and p.get("leetcode_slug") else None,
            "retake_of": linked(original) if original else None,
            "retakes": [linked(r) for r in review.retakes_of(d)],
            "can_retake": bool(parts), "shape": m.get("shape"),
            "stub": review.first_stub(parts) if lang == "python" else "",
            "starters": {n: backend.STARTERS[n] for n in (["server.ts", "App.tsx"] if m.get("shape") == "fullstack"
                                                          else ["server.ts"])} if lang == "ts" else None}


# ---------- today ----------
# The Today page: the coding queue (scripts/today.py), the next unit to learn and the ones waiting for proof
# (scripts/map.py), what the last scored round said to revisit, and the dated roadmap. All of it is computed by the
# scripts /prep itself runs, so the page and /prep always agree.

UNIT_PARTS = {"Why it matters": "matters", "Learn from": "learn", "The core ideas": "ideas", "Stop here": "stop",
              "Prove it": "prove"}


def unit_parts(section):
    """Split a unit's section into its labelled parts (markdown, still wrapped as in the file)."""
    out = {}
    if not section:
        return out
    labels = "|".join(map(re.escape, UNIT_PARTS))
    for m in re.finditer(rf"^\*\*({labels}):\*\*(.*?)(?=^\*\*(?:{labels}):\*\*|\Z)", section, re.S | re.M):
        out[UNIT_PARTS[m.group(1)]] = m.group(2).strip()
    return out


def mock_proof(prove):
    # A unit whose proof is a spoken round can start from the page; drills, experiments and timed practice run in /prep.
    return "mock room" in (prove or "").lower()


def problem_json(p, labelled=True):
    # Solve on LeetCode, where Pair can see the editor; NeetCode keeps the solution video for afterwards.
    out = {"slug": p["neetcode_slug"], "name": p["name"], "difficulty": p["difficulty"], "tier": p["tier"],
           "url": f"https://leetcode.com/problems/{p['leetcode_slug']}/",
           "solution_url": f"https://neetcode.io/problems/{p['neetcode_slug']}/question"}
    if p["tier"] == "plus":
        # Practice-bank problems aren't on NeetCode; LeetCode's own solutions tab is the honest place to send them.
        out["solution_url"] = f"https://leetcode.com/problems/{p['leetcode_slug']}/solutions/"
    # The mixed slot is unlabeled on purpose: naming the pattern is the exercise.
    return {**out, "category": p["category"]} if labelled else out


def unit_json(m, u, today):
    loop = u["due_loop"]
    return {"id": u["id"], "title": u["title"], "area": u["area"], "hours": float(u["hours"]), "status": u["status"],
            "why": m.why(u), "due": None if u["due"] == m.FAR else u["due"].isoformat(),
            "days": None if u["due"] == m.FAR else (u["due"] - today).days,
            "loop": loop["name"] if loop else None, "late": u["due"] <= today}


def last_advice():
    """The newest scored round's verdict, its fix first and the map units it said to revisit."""
    for info in recent_sessions():
        if not info["scored"] or info.get("drill"):
            continue
        card = scorecard_summary((SESSIONS / info["id"] / "scorecard.md").read_text(errors="replace"))
        ids = [u for u in card.get("units") or [] if isinstance(u, str)]
        rows = {u["id"]: u for u in map_rows()}
        fix = card.get("fix_first")
        return {"id": info["id"], "mode": info["mode"], "at": info["at"], "verdict": info["verdict"],
                "fix_first": fix if isinstance(fix, str) else None,
                "units": [{"id": i, "title": rows[i]["title"], "status": rows[i]["status"]} for i in ids if i in rows]}
    return None


def loop_state(today=None):
    """The loop (scripts/loop.py): yesterday's problems again, from blank, then a slightly different one. Optional
    everywhere: a page or Pair that can't read it works as before."""
    try:
        return script("loop").state(today or dt.date.today())
    except Exception as e:
        print(f"loop: {e!r}", file=sys.stderr)
        return None


def protocol_today():
    """Today's edge hunts, for Today's strip: {left, done, minutes}, or None when there are no hunts."""
    try:
        p = script("protocol").state()
    except Exception as e:  # a half-written hunt file: Today still loads
        print(f"protocol: {e!r}", file=sys.stderr)
        return None
    return {"left": len(p["today"]), "done": len(p["done"]), "minutes": p["minutes"]} if p["total"] else None


def today_data():
    m, t = script("map"), script("today")
    today = dt.date.today()
    lp = loop_state(today)
    # A problem in the loop is re-solved from blank there, so it isn't also a two-minute review here.
    q = t.build_queue(today, skip=set(lp["slugs"]) if lp else ())
    try:
        in_practice = script("practice").open_slugs()
    except Exception as e:  # Practice is optional here
        print(f"practice: {e!r}", file=sys.stderr)
        in_practice = set()

    def row(p, labelled=True):
        # A problem still open in their practice set is unlabeled there, so it's unlabeled here too.
        if p["leetcode_slug"] in in_practice:
            return {**problem_json(p, False), "practice": True}
        return problem_json(p, labelled)
    units, _ = m.load()
    by_id = {u["id"]: u for u in units}

    learn = []
    for u in m.next_up(units):
        parts = unit_parts(m.unit_section(u))
        learn.append({**unit_json(m, u, today), **parts, "command": f"/prep learn {u['id']}"})
    prove = []
    for u in m.to_prove(units):
        parts = unit_parts(m.unit_section(u))
        prove.append({**unit_json(m, u, today), "prove": parts.get("prove", ""),
                      "mode": AREA_MODE.get(u["area"]) if mock_proof(parts.get("prove")) else None,
                      "command": f"/prep learn {u['id']}"})

    # The schedule mutates the units it lays out, so it gets its own fresh copy.
    plan_units, _ = m.load()
    try:
        sch = m.schedule(plan_units, today, 2.0, 4.0, 0.5, False)
    except ValueError:
        sch = {"scheduled": [], "unscheduled": [], "windows": []}
    roadmap = [{**unit_json(m, u, today), "start": u["start"].isoformat(), "finish": u["finish"].isoformat(),
                "late": m.is_late(u)} for u in sch["scheduled"]]

    return {
        "date": today.isoformat(),
        "queue": {
            "stats": q["stats"],
            "done": [{**row(d["problem"], d["kind"] != "mixed"), "result": d["result"], "kind": d["kind"]}
                     for d in q["done"]],
            "recalls": [row(p) for p in q["recalls"]],
            "due": [{**row(d["problem"]), "when": d["when"].isoformat(), "streak": d["streak"]}
                    for d in q["due"]],
            "due_total": q["due_total"],
            "fresh": [{**row(f["problem"]), "pattern": f["pattern"],
                       "pattern_title": by_id[f["pattern"]]["title"] if f["pattern"] in by_id else None,
                       "pattern_hours": float(by_id[f["pattern"]]["hours"]) if f["pattern"] in by_id else None}
                      for f in q["fresh"]],
            "mixed": problem_json(q["mixed"], labelled=False) if q["mixed"] else None,
            "mixed_done": q["mixed_done"],
        },
        "loop": lp,
        "protocol": protocol_today(),
        "learn": learn,
        "prove": prove,
        "loops": [{k: l[k] for k in ("id", "name", "date", "days", "firm")} for l in upcoming_loops()],
        "advice": last_advice(),
        "areas": m.area_stats(units),
        "roadmap": {"units": roadmap, "unscheduled": [u["id"] for u in sch["unscheduled"]],
                    "late": sum(1 for u in roadmap if u["late"]),
                    "windows": [w.get("why", "") for w in sch["windows"]]},
    }


def sync_map(s, summary):
    """A unit-proof round moves the map itself: passed means proved; failing a unit already proved reopens it.

    /prep's debrief can still reverse it (their own account of the round outranks the scorecard). Only the explicit
    proof verdict moves anything: the units a scorecard recommends are advice, left for the debrief to weigh.
    """
    if not s.unit:
        return None
    passed = summary.get("unit_passed")
    row = map_row(s.unit)
    if not row or passed not in (True, False):
        return None
    before = row["status"]
    after = "proved" if passed else ("learned" if before == "proved" else before)
    if after == before:
        return {"unit": s.unit, "title": row["title"], "from": before, "to": after, "passed": passed}
    verb = "passed" if passed else "failed"
    try:
        script("map").change_status(s.unit, after, f"{verb} its proof in Mock Room round {s.dir.name}")
    except (ValueError, OSError) as e:
        print(f"map sync failed for {s.unit}: {e}", file=sys.stderr)
        return None
    return {"unit": s.unit, "title": row["title"], "from": before, "to": after, "passed": passed}


# ---------- HTTP ----------

class BadRequest(Exception):
    pass


# ---------- the Claude login ----------

_health = {"at": 0.0, "signed_in": None}


def claude_signed_in():
    """True or False from `claude auth status`, None if it can't tell. Cached for a minute.

    Everything here runs on their subscription through the CLI's own login, and that login expires; a stale one
    makes every interview and Pair answer fail, so the page says so up front.
    """
    if time.time() - _health["at"] < 60:
        return _health["signed_in"]
    try:
        p = subprocess.run([*CLAUDE_CMD, "auth", "status"], capture_output=True, text=True, timeout=15)
        signed_in = bool(json.loads(p.stdout).get("loggedIn"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        signed_in = None
    _health.update(at=time.time(), signed_in=signed_in)
    return signed_in


RUN_OUTPUT_CAP = 64 * 1024 * 1024  # a print loop stops here (the kernel ends it) instead of filling the disk
RUN_TAIL = 8000


def run_capped(cmd, cwd, timeout, stdin="", env=None):
    """Run their code and return (stdout tail, stderr tail, exit code or None on a timeout).

    Output goes to temporary files, not this process's memory, and each is capped by RLIMIT_FSIZE, so a runaway
    print loop can't take the server (and their interview) down with it. Bytes that aren't UTF-8 are shown, not
    fatal. The program's whole process group is killed afterwards, whether it finished or timed out, so nothing it
    started outlives the run.
    """
    def limits():
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE, (RUN_OUTPUT_CAP, RUN_OUTPUT_CAP))

    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=out, stderr=err, env=env and compat.child_env(env),
                             **compat.sandbox(limits))
        try:
            try:
                p.stdin.write(stdin.encode())
                p.stdin.close()
            except BrokenPipeError:  # it exited without reading its input
                pass
            try:
                code = p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                code = None
        finally:
            compat.kill_tree(p)
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass

        def tail(f):
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - RUN_TAIL))
            text = f.read().decode("utf-8", errors="replace")
            return ("…" + text) if size > RUN_TAIL else text

        return tail(out), tail(err), code


review.configure(run_capped)  # answer keys' Python runs in the same sandbox as theirs
coach.configure(script, run_capped)


def pair_context(leetcode_slug, advance=False):
    """Where a LeetCode problem sits in their prep: its bank row, today's queue slot, and the last time the user logged it.

    advance=True (right after Pair logs a solve) lets a finished practice problem get its successor picked, so the
    log card can offer it."""
    t = script("today")
    p = next((p for p in t.load_bank() if p["leetcode_slug"] == leetcode_slug), None)
    if not p:
        return {"bank": None, "queue": None, "last": None}
    lp = loop_state()
    q = t.build_queue(dt.date.today(), skip=set(lp["slugs"]) if lp else ())
    nc = p["neetcode_slug"]
    try:
        practice = script("practice").in_stream(leetcode_slug, advance)
    except Exception as e:  # no bank built yet, a state file mid-write, a rebuilt bank: Pair works without it
        print(f"practice: {e!r}", file=sys.stderr)
        practice = None
    if practice:
        # Part of their practice set: unlabeled like the mixed slot, plus where it sits and what comes next. Once
        # it's done, the reveal goes along, so Pair can say which pattern it was right after the user logs it.
        item = practice["item"]
        practice = {"index": practice["index"], "mode": practice["mode"],
                    "next": practice["next"], "done": item["state"] != "todo",
                    "reveal": {k: item["reveal"][k] for k in ("pattern", "category", "twist")} if item["state"] != "todo" else None}
    today_slot = ("recall" if any(x["neetcode_slug"] == nc for x in q["recalls"])
            else "review" if any(x["problem"]["neetcode_slug"] == nc for x in q["due"])
            else "new" if any(x["problem"]["neetcode_slug"] == nc for x in q["fresh"])
            else "mixed" if q["mixed"] and q["mixed"]["neetcode_slug"] == nc
            else "done" if any(x["problem"]["neetcode_slug"] == nc for x in q["done"]) else None)
    # In the loop, it's an again (from a blank editor, while it's fresh) or the next, slightly different problem.
    loop = None
    if lp and lp["slugs"].get(leetcode_slug) and today_slot != "done":
        loop = lp["slugs"][leetcode_slug]
        today_slot = loop["kind"]
    # An open set problem is practice; once it's done, a review or recall that comes due on Today takes the slot back.
    slot = ("practice" if practice and (not practice["done"] or today_slot in (None, "done")) else today_slot)
    if slot != "practice":
        practice = None
    tries = [a for a in t.load_log() if a["slug"] == nc and a["result"] != "seen"]
    last = {"date": tries[-1]["date"], "result": tries[-1]["result"]} if tries else None
    labelled = slot not in ("mixed", "practice") or (practice and practice["mode"] == "track")
    # Right after a log: what the loop has next for them (this problem's sibling, if solving it alone unlocked one).
    # (advance is only ever set right after the log was written, so the loop read above already includes it.)
    after = None
    if advance and lp:
        n = next((n for n in lp["next"] if n["after"]["slug"] == leetcode_slug), None)
        after = {"next": {"title": n["problem"]["title"], "url": n["problem"]["url"], "slug": n["problem"]["slug"]}
                 if n else None,
                 "tomorrow": any(x["slug"] == leetcode_slug for x in lp["tomorrow"])}
    return {"bank": {"name": p["name"], "category": p["category"] if labelled else None,
                     "neetcode_slug": nc}, "queue": slot, "last": last, "practice": practice,
            "loop": loop if slot in ("again", "next") else None, "loop_after": after}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, body, ctype):
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local_host(self):
        # A page on another site can point its own domain at 127.0.0.1 (DNS rebinding) and then read ours, token
        # included. Its requests still carry its own Host header, so serve only requests addressed to localhost.
        return re.match(r"^(localhost|127\.0\.0\.1)(:\d+)?$", self.headers.get("Host", "")) is not None

    def do_GET(self):
        busy_mark()
        if not self.local_host():
            return self.send_json({"error": "forbidden"}, 403)
        path = self.path.split("?")[0]
        f = (STATIC / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if STATIC in f.parents and f.is_file():
            if f.suffix == ".html":  # pages get this server's token; nothing else on the web can read it
                return self.send_file(f.read_text().replace("__ROOM_TOKEN__", TOKEN).encode(), "text/html")
            ctype = {".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml"}.get(f.suffix, "text/plain")
            return self.send_file(f.read_bytes(), ctype)
        self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        busy_mark()
        origin = self.headers.get("Origin", "")
        route = self.path.split("?")[0]
        # The Pair extension can't read the page token, but no web page can send its Origin, so that's its pass.
        from_pair = route.startswith("/api/pair/") and route != "/api/pair/notes" and origin == pair.EXTENSION_ORIGIN
        if not self.local_host() or not from_pair and (
                self.headers.get("X-Room-Token") != TOKEN
                or (origin and not re.match(r"^http://(localhost|127\.0\.0\.1):\d+$", origin))):
            return self.send_json({"error": "forbidden"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(req, dict):
                raise ValueError
        except ValueError:
            return self.send_json({"error": "bad request body"}, 400)
        # api_ prefixes, because BaseRequestHandler already owns names like setup() and finish().
        routes = {"/api/setup": self.api_setup, "/api/start": self.api_start, "/api/turn": self.api_turn,
                  "/api/run": self.api_run, "/api/end": self.api_end, "/api/code": self.api_code,
                  "/api/term/start": self.api_term_start, "/api/term/stream": self.api_term_stream,
                  "/api/term/input": self.api_term_input, "/api/term/resize": self.api_term_resize,
                  "/api/stt-token": self.api_stt_token, "/api/tts": self.api_tts,
                  "/api/bakeoff": self.api_bakeoff, "/api/home": self.api_home, "/api/session": self.api_session,
                  "/api/today": self.api_today, "/api/log": self.api_log,
                  **{f"/api/problems{k}": self.practice_safe(f) for k, f in (
                      ("", self.api_problems), ("/next", self.api_problems_next), ("/guess", self.api_problems_guess),
                      ("/skip", self.api_problems_skip), ("/log", self.api_problems_log))},
                  "/api/insights": self.practice_safe(self.api_insights),
                  **{f"/api/protocol{k}": self.practice_safe(f) for k, f in (
                      ("", self.api_protocol), ("/card", self.api_protocol_card), ("/check", self.api_protocol_check),
                      ("/rounds", self.api_protocol_rounds))},
                  **{f"/api/sets{k}": self.practice_safe(f) for k, f in (
                      ("", self.api_sets), ("/read", self.api_sets_read), ("/mark", self.api_sets_mark))},
                  **{f"/api/reps{k}": self.practice_safe(f) for k, f in (
                      ("", self.api_reps), ("/card", self.api_reps_card), ("/check", self.api_reps_check),
                      ("/done", self.api_reps_done))},
                  "/api/health": self.api_health, "/api/pair/ping": self.api_pair_ping,
                  "/api/pair/open": self.api_pair_open, "/api/pair/ask": self.api_pair_ask,
                  "/api/pair/log": self.api_pair_log, "/api/pair/close": self.api_pair_close,
                  "/api/pair/notes": self.api_pair_notes, "/api/answer": self.api_answer,
                  "/api/lesson": self.api_lesson, "/api/lesson/change": self.api_lesson_change,
                  "/api/practice/check": self.api_practice_check, "/api/practice/run": self.api_practice_run,
                  "/api/backend/sync": self.api_backend_sync, "/api/backend/request": self.api_backend_request,
                  "/api/backend/state": self.api_backend_state, "/api/backend/restart": self.api_backend_restart,
                  "/api/talk": self.api_talk, "/api/talk/ask": self.api_talk_ask,
                  "/api/pair/solutions": self.api_pair_solutions, "/api/pair/solutions/state": self.api_pair_solutions_state}
        if route not in routes:
            return self.send_json({"error": "unknown route"}, 404)
        try:
            return routes[route](req)
        except BadRequest as e:
            return self.send_json({"error": str(e)}, 400)

    def api_setup(self, req):
        units = [{"id": u["id"], "title": u["title"], "status": u["status"]} for u in map_rows()]
        return self.send_json({"name": voice.env().get("YOUR_NAME", "").strip(), "modes": MODES, "companies": companies(), "units": units, "backend": backend.available(), "nvim": NVIM_OK,
                               "services": voice.available(), "voices": voice.VOICES, "voice_status": voice.status(),
                               "bakeoff": bakeoff.summary(), "bakeoff_script": bakeoff.SCRIPT,
                               "bakeoff_keyterms": (bakeoff.TERMS + VOCAB["common"])[:MAX_KEYTERMS], "general_keyterms": VOCAB["common"] + VOCAB["fundamentals"]})

    def api_home(self, req):
        units = map_rows()
        # The map's statuses are todo, learned and proved (scripts/map.py).
        count = lambda s: sum(1 for u in units if u.get("status") == s)
        return self.send_json({"loops": upcoming_loops(), "recent": recent_sessions(int(req.get("limit") or 0) or None),
                               "map": {"units": len(units), "proved": count("proved"), "learned": count("learned")}})

    def api_today(self, req):
        try:
            return self.send_json(today_data())
        except Exception as e:  # a hand-edited map or a script mid-edit; say so instead of dropping the connection
            print(f"today: {e!r}", file=sys.stderr)
            return self.send_json({"error": f"the prep scripts failed ({type(e).__name__}: {e})"}, 500)

    # ---------- the practice bank (scripts/practice.py; the page's Practice view) ----------

    def practice_safe(self, fn):
        """A practice route that answers with JSON whatever goes wrong (a rebuilt bank, a hand-edited file), so the
        page can say what happened instead of losing the connection."""
        def run(req):
            try:
                return fn(req)
            except BadRequest:
                raise
            except Exception as e:
                print(f"practice: {e!r}", file=sys.stderr)
                return self.send_json({"error": f"practice failed ({type(e).__name__}: {e})"}, 500)
        return run

    def problems_status(self):
        try:
            # The loop goes along: its agains and nexts come before new problems, on this page as on Today.
            return {**script("practice").status(), "loop": loop_state()}
        except Exception as e:  # the bank missing, a data file mid-edit, a rebuilt bank: say so instead of dropping
            print(f"practice: {e!r}", file=sys.stderr)
            raise BadRequest(f"the practice bank couldn't be read ({type(e).__name__}: {e})")

    def api_problems(self, req):
        return self.send_json(self.problems_status())

    def api_problems_next(self, req):
        """The problem to do now: the current one if it's still open, else a new pick. "mode" (mixed, track,
        company) with "key", and "premium", change what this and later picks draw from; "replace" puts an open
        current problem back (its pattern unseen) and picks another under the new focus."""
        mode = req.get("mode") if req.get("mode") in ("mixed", "track", "company") else None
        try:
            script("practice").next_problem(mode, str(req.get("key") or "") or None,
                                            bool(req["premium"]) if "premium" in req else None, bool(req.get("replace")))
        except ValueError as e:
            raise BadRequest(str(e))
        return self.send_json(self.problems_status())

    def api_problems_guess(self, req):
        try:
            script("practice").guess(str(req.get("slug") or ""), str(req.get("guess") or ""))
        except ValueError as e:
            raise BadRequest(str(e))
        return self.send_json(self.problems_status())

    def api_problems_skip(self, req):
        try:
            script("practice").skip(str(req.get("slug") or ""), undo=bool(req.get("undo")))
        except ValueError as e:
            raise BadRequest(str(e))
        return self.send_json(self.problems_status())

    def api_problems_log(self, req):
        """A result for a practice problem, logged the way /prep log would, for a solve Pair didn't log (another
        site, or the extension off). With "undo", removes that row again while it's still the log's last line."""
        lg = script("log")
        if req.get("undo"):
            with LOG_LOCK:
                undone = isinstance(req["undo"], dict) and lg.unrecord(req["undo"])
            if not undone:
                raise BadRequest("that result is no longer the last one logged, so it wasn't removed")
            return self.send_json(self.problems_status())
        result = req.get("result")
        if result not in ("cold", "hint", "fail"):
            raise BadRequest("result must be cold, hint or fail")
        slug = str(req.get("slug") or "")
        p = next((p for p in script("today").load_bank() if p["leetcode_slug"] == slug), None)
        if not p:
            raise BadRequest("that problem isn't in your bank")
        where = script("practice").in_stream(slug)
        if not where or not where["current"]:
            raise BadRequest("that isn't your current practice problem")
        if where["item"]["state"] == "done":
            # Pair (or another tab) logged it already; a second row would reset its review schedule.
            raise BadRequest("it's already logged; reload to see how it went")
        minutes = str(int(req["minutes"])) if str(req.get("minutes") or "").isdigit() else ""
        with LOG_LOCK:
            row = lg.record(p, result, minutes, "logged in Practice (practice set)")
        return self.send_json({**self.problems_status(), "row": row})

    # ---- what the room knows about their practice (scripts/insights.py), for the You page ----
    def api_insights(self, req):
        return self.send_json(script("insights").profile())

    # ---- one-off sets: practice Claude puts in the room for one occasion (scripts/sets.py) ----
    def api_sets(self, req):
        return self.send_json(script("sets").state(script("reps")))

    def api_sets_read(self, req):
        sets = script("sets")
        try:
            return self.send_json(sets.read(str(req.get("set") or ""), str(req.get("item") or "")))
        except sets.SetError as e:
            raise BadRequest(str(e))

    def api_sets_mark(self, req):
        sets = script("sets")
        try:
            sets.mark(str(req.get("set") or ""), str(req.get("item") or ""), bool(req.get("done")))
        except sets.SetError as e:
            raise BadRequest(str(e))
        return self.send_json(sets.state(script("reps")))

    # ---- reps: timed drills of the Python and the building blocks (scripts/reps.py) ----
    def api_reps(self, req):
        return self.send_json(script("reps").build())

    def rep_id(self, req):
        rid = req.get("id")
        if not isinstance(rid, str) or rid not in script("reps").catalog()["by_id"]:
            raise BadRequest("no such rep")
        return rid

    def api_reps_card(self, req):
        mode = req.get("mode") if req.get("mode") in ("learn", "recall") else "recall"
        return self.send_json(script("reps").card(self.rep_id(req), mode))

    # ---- the protocol's drills (scripts/protocol.py): edge hunts ----
    def api_protocol(self, req):
        return self.send_json(script("protocol").state())

    def api_protocol_rounds(self, req):
        return self.send_json(protocol_moves())

    def api_protocol_card(self, req):
        try:
            return self.send_json(script("protocol").card(str(req.get("id") or "")))
        except ValueError as e:
            raise BadRequest(str(e))

    def api_protocol_check(self, req):
        if not isinstance(req.get("code"), str):
            raise BadRequest("no code")
        try:
            return self.send_json(script("protocol").check(str(req.get("id") or ""), req["code"], req.get("seconds"),
                                                           run_capped))
        except ValueError as e:
            raise BadRequest(str(e))

    def api_reps_check(self, req):
        rid, code = self.rep_id(req), req.get("code")
        if not isinstance(code, str):
            raise BadRequest("no code")
        return self.send_json(script("reps").check(rid, code, run_capped))

    def api_reps_done(self, req):
        try:
            return self.send_json(script("reps").record(
                self.rep_id(req), req.get("mode"), req.get("ok"), req.get("seconds"), variant=req.get("variant"),
                wall=req.get("wall"), runs=req.get("runs"), errors=req.get("errors"), queued=req.get("queued"),
                plan=req.get("plan")))
        except (ValueError, KeyError) as e:
            raise BadRequest(str(e))

    def api_log(self, req):
        """Log one coding-queue result the way scripts/log.py does, then return the updated day.

        With "undo", removes that same row again, but only if it is still the log's last line, so an undo can never
        delete an attempt logged after it (from /prep, say).
        """
        lg = script("log")
        if req.get("undo"):
            row = req["undo"]
            with LOG_LOCK:
                undone = isinstance(row, dict) and lg.unrecord(row)
            if not undone:
                raise BadRequest("that result is no longer the last one logged, so it wasn't removed")
            return self.send_json({"today": today_data()})
        result = req.get("result")
        if result not in ("cold", "hint", "fail", "recall"):
            raise BadRequest("result must be cold, hint, fail or recall")
        p = next((p for p in script("today").load_bank() if p["neetcode_slug"] == req.get("slug")), None)
        if not p:
            raise BadRequest("no such problem")
        with LOG_LOCK:
            row = lg.record(p, result, note="logged in the Mock Room")
        return self.send_json({"row": row, "today": today_data()})

    def api_health(self, req):
        return self.send_json({"signed_in": claude_signed_in()})

    # ---------- Pair (pair.py; the extension is pair/extension) ----------

    def api_pair_ping(self, req):
        return self.send_json({"ok": True, "signed_in": claude_signed_in(), "live": len(pair.sessions)})

    def api_pair_open(self, req):
        """Start (or find) the helper for one problem. The extension sends what it read from the page: a LeetCode
        problem, or a NeetCode one (site "neetcode"), which the bank maps to its LeetCode slug so a problem is one
        problem wherever the user solves it (its log, its queue slot, their past code). The answer says which slug it is."""
        slug = str(req.get("slug") or "")
        if not re.fullmatch(r"[a-z0-9-]{1,100}", slug):
            raise BadRequest("slug must be a problem slug")
        site = "neetcode" if req.get("site") == "neetcode" else "leetcode"
        if site == "neetcode":
            row = next((p for p in script("today").load_bank() if p["neetcode_slug"] == slug), None)
            url = f"https://neetcode.io/problems/{slug}/question"
            slug = row["leetcode_slug"] if row and row.get("leetcode_slug") else slug
        else:
            url = f"https://leetcode.com/problems/{slug}/"
        info = {"slug": slug, "site": site, "url": url,
                "title": str(req.get("title") or "")[:200], "difficulty": str(req.get("difficulty") or "")[:20],
                "statement": str(req.get("statement") or "")[:30000],
                "tags": [str(t)[:40] for t in (req.get("tags") or [])][:12] if isinstance(req.get("tags"), list) else [],
                "hints": [str(h)[:1000] for h in (req.get("hints") or [])][:8] if isinstance(req.get("hints"), list) else []}
        context = pair_context(slug)
        # When this attempt began (the page's clock), so hints already taken on it still count after a reopen.
        try:
            since = float(req.get("started") or 0) / 1000 or None
        except (TypeError, ValueError):
            since = None
        try:
            s = pair.open_session(info, context, since)
        except OSError as e:
            return self.send_json({"error": f"couldn't start Claude: {e}"}, 502)
        return self.send_json({"sid": s.id, **context, "hints": s.hints, "level": s.level, "slug": slug,
                               "signed_in": claude_signed_in()})

    def api_pair_solutions(self, req):
        """The user's past code, from the extension: submissions it imported from their LeetCode history, and each Submit it
        saw. Pair's my_solutions tool reads them back (solutions.py)."""
        added = solutions.add(req.get("records"))
        return self.send_json({"added": added, **solutions.state()})

    def api_pair_solutions_state(self, req):
        out = solutions.state()
        if req.get("candidates"):
            # Problems to ask LeetCode about one by one, when its list of all their submissions comes back empty:
            # every problem in their bank, everything in their practice log, and whatever is already kept.
            t = script("today")
            bank = t.load_bank()
            by_nc = {p["neetcode_slug"]: p["leetcode_slug"] for p in bank}
            # The NeetCode 250, not the practice bank's additions: asking LeetCode about 275 more problems one by one
            # would mostly ask about problems the user has never opened (anything the user did is in their log or kept already).
            slugs = [p["leetcode_slug"] for p in bank if p.get("leetcode_slug") and p.get("tier") != "plus"]
            slugs += [by_nc.get(a["slug"], a["slug"]) for a in t.load_log()]
            slugs += [r.get("slug") for r in solutions.load()]
            out["candidates"] = [x for x in dict.fromkeys(slugs) if x and re.fullmatch(r"[a-z0-9-]{1,100}", x)]
        return self.send_json(out)

    def api_pair_ask(self, req):
        s = pair.get(req.get("sid"))
        if not s:
            return self.send_json({"error": "no such session"}, 404)
        if s.lock.locked():
            return self.send_json({"error": "busy"}, 409)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        gone = False

        def emit(obj):
            nonlocal gone
            if gone:
                return
            try:
                self.wfile.write(f"data: {json.dumps(obj)}\n\n".encode())
                self.wfile.flush()
            except OSError:
                gone = True  # the tab went away; keep draining so the next answer starts clean

        try:
            for kind, value in s.ask(req):
                emit({"kind": kind, "text": value} if kind == "text" else {"kind": kind, **value})
        except pair.PairError as e:
            emit({"kind": "error", "text": str(e)})
        except Exception as e:  # the headers are sent; whatever broke, the page still needs its "done"
            print(f"pair: {e!r}", file=sys.stderr)
            emit({"kind": "error", "text": f"Pair hit an error ({type(e).__name__}); ask again."})
        emit({"kind": "done"})

    def api_pair_log(self, req):
        """Log a LeetCode solve to data/log.tsv as /prep log would. Pair counts only algorithm help as a hint."""
        lg = script("log")
        if req.get("undo"):
            with LOG_LOCK:
                undone = isinstance(req["undo"], dict) and lg.unrecord(req["undo"])
            if not undone:
                raise BadRequest("that result is no longer the last one logged, so it wasn't removed")
            # The log picked the next practice problem; with the log gone, so goes that pick (if the user hasn't begun it).
            try:
                row = next((p for p in script("today").load_bank() if p["neetcode_slug"] == req["undo"].get("slug")), None)
                if row:
                    script("practice").take_back_advance(row["leetcode_slug"])
            except Exception as e:
                print(f"practice: {e!r}", file=sys.stderr)
            return self.send_json({"undone": True})
        result = req.get("result")
        if result not in ("cold", "hint", "fail", "recall"):
            raise BadRequest("result must be cold, hint, fail or recall")
        slug = str(req.get("slug") or "")
        p = next((p for p in script("today").load_bank() if p["leetcode_slug"] == slug), None)
        if not p:
            raise BadRequest("Not in your problem bank, so there's nothing to log.")
        s = pair.get(req.get("sid"))
        wall = int(req["minutes"]) if str(req.get("minutes") or "").isdigit() else None
        active = int(req["active_minutes"]) if str(req.get("active_minutes") or "").isdigit() else None
        # The log keeps the minutes the user was at it, not how long the tab was open: a night with LeetCode left open
        # isn't a 600-minute solve, and the benchmark and the level read these minutes. Wall time goes to the
        # activity journal with the rest of the attempt.
        use = active if active is not None and (wall is None or active <= wall) and active > 0 else wall
        minutes = str(use) if use is not None else ""
        note = "logged by Pair" + (f": {s.hints} hint{'s' if s.hints != 1 else ''}, {s.asks} question{'s' if s.asks != 1 else ''}"
                                   if s else "")
        # today.py reads this marker to keep a practice-set solve out of the day's caps. The session's own context
        # says whether it was opened from a set (that holds even if the user started a new set since); a guarded check
        # covers a session from before the server restarted. Nothing here may stop the solve from being logged.
        try:
            practiced = bool(s and (s.context or {}).get("queue") == "practice") or pair_context(slug).get("queue") == "practice"
        except Exception as e:
            print(f"practice: {e!r}", file=sys.stderr)
            practiced = False
        if practiced:
            note += " (practice set)"
        with LOG_LOCK:
            row = lg.record(p, result, minutes, note)
        try:  # the attempt's detail, for the insights; nothing here may stop the solve from being logged
            script("activity").append("attempt", slug=slug, result=result, wall=wall, active=active,
                                      runs=req.get("runs"), fails=req.get("fails"), level=req.get("level"),
                                      practice=practiced)
        except Exception as e:
            print(f"activity: {e!r}", file=sys.stderr)
        return self.send_json({"row": row, "context": pair_context(slug, advance=True)})

    def api_pair_close(self, req):
        # Left without logging, after real work: worth knowing (an attempt that stalled, or a solve never logged).
        try:
            active = int(req.get("active_minutes") or 0)
            if not req.get("logged") and req.get("slug") and (active >= 2 or int(req.get("runs") or 0) > 0):
                script("activity").append("left", slug=str(req["slug"])[:120], active=active, runs=req.get("runs"),
                                          fails=req.get("fails"), level=req.get("level"),
                                          accepted=bool(req.get("accepted")))
        except (TypeError, ValueError) as e:
            print(f"activity: {e!r}", file=sys.stderr)
        pair.close(req.get("sid"))
        return self.send_json({"ok": True})

    def api_pair_notes(self, req):
        return self.send_json({"notes": pair.notes(int(req.get("limit") or 12))})

    def api_session(self, req):
        """One saved round, for reading its scorecard again from history."""
        name = str(req.get("id") or "")
        if not SESSION_NAME.fullmatch(name) or not (SESSIONS / name).is_dir():
            raise BadRequest("no such round")
        d = SESSIONS / name
        try:
            info = session_info(d)
        except (ValueError, OSError):  # a folder name that isn't a real date, unreadable files
            info = None
        if not info:
            raise BadRequest("no such round")
        card = (d / "scorecard.md").read_text(errors="replace") if (d / "scorecard.md").exists() else ""
        since = SCORING.get(d)
        return self.send_json({**info, "scorecard": card, "dir": str(d), "review": review_json(d),
                               "scoring_for": round(time.time() - since) if since else None,
                               "lesson": coach.state(d), **SCORED.get(d.name, {})})

    def api_lesson(self, req):
        """What a round changed in their practice: where it stands, or (write: true) work it out now, for a round
        scored before the coach existed or one whose last try failed."""
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        if req.get("write"):
            if d in SCORING or not coach.eligible(d):
                raise BadRequest("only a scored round with an editor, from the last 30 days, gets a lesson")
            if coach.state(d)["status"] in ("none", "failed"):
                coach.start(d)
        return self.send_json(coach.state(d))

    def api_lesson_change(self, req):
        """Take one part of a round's lesson out of their practice, or (keep: true) put it back."""
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        try:
            return self.send_json(coach.change(d, str(req.get("item") or ""), keep=bool(req.get("keep"))))
        except coach.CoachError as e:
            raise BadRequest(str(e))

    def api_answer(self, req):
        """A round's answer key: where it stands, or (write: true) start writing it."""
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        if req.get("write"):
            if review.answer_state(d)["status"] == "none":
                raise BadRequest("this round has no coding problem to write an answer key for")
            if not claude_signed_in():
                raise BadRequest("Claude Code is signed out. Run `claude auth login`, then try again.")
            review.start_answer(d, force=bool(req.get("force")))
        return self.send_json(review.answer_state(d))

    def api_practice_check(self, req):
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        try:
            return self.send_json(review.check_attempt(d, req.get("code"), req.get("seconds"), req.get("start"), req.get("peeked")))
        except review.ReviewError as e:
            raise BadRequest(str(e))

    # ---- talking a round over with its interviewer (talk.py) ----
    def api_talk(self, req):
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        if req.get("start_over"):
            talk.start_over(d)
        return self.send_json({"history": talk.history(d), "name": talk.interviewer_name(d)})

    def api_talk_ask(self, req):
        d = review.round_dir(req.get("id"))
        if not d:
            raise BadRequest("no such round")
        if any(s.dir == d and not s.ended for s in list(sessions.values())):
            raise BadRequest("this round is still going")
        if not claude_signed_in():
            raise BadRequest("Claude Code is signed out. Run `claude auth login`, then try again.")
        try:
            reply = talk.ask(d, req.get("text"))
        except talk.TalkError as e:
            raise BadRequest(str(e))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        gone = False

        def emit(kind, text=""):
            nonlocal gone
            if gone:
                return
            try:
                self.wfile.write(f"data: {json.dumps({'kind': kind, 'text': text})}\n\n".encode())
                self.wfile.flush()
            except OSError:
                gone = True  # keep reading the reply anyway, so it's saved and the process is ready for the next one

        try:
            for chunk in reply:
                emit("say", chunk)
        except talk.TalkError as e:
            emit("error", "Still answering your last message." if str(e) == "busy" else str(e))
        except TurnTimeout:
            emit("error", "The interviewer took too long to answer. Ask again.")
        except Exception as e:  # the process died; the next message starts a new one from the saved conversation
            emit("error", f"The interviewer process failed ({e}). Ask again.")
        emit("done")

    # ---- a back-end server: a live round's (by sid), or a loose one for practice and review (by key) ----
    def sandbox_for(self, req):
        if req.get("sid"):
            s = self.live_session(req)
            if not s.sandbox:
                raise BadRequest("this round has no server")
            if s.term:  # Neovim saves to disk; the server runs what's saved
                s.sandbox.sync(s.files())
            return s.sandbox, s
        key = str(req.get("key") or "")
        if not re.fullmatch(r"[\w:-]{1,80}", key):
            raise BadRequest("no server key")
        return backend.loose(key, lambda: Path(tempfile.mkdtemp(prefix="mockroom-server-"))), None

    def api_backend_sync(self, req):
        sb, _ = self.sandbox_for(req)
        if isinstance(req.get("files"), dict):
            sb.sync({str(k): str(v) for k, v in req["files"].items()})
        if req.get("start"):  # in the background, once their edits settle, as a watcher like nodemon does
            threading.Thread(target=sb.ensure, args=(1.0,), daemon=True).start()
        return self.send_json(sb.state(int(req.get("log_since") or 0), int(req.get("ex_since") or 0)))

    def api_backend_request(self, req):
        sb, s = self.sandbox_for(req)
        if isinstance(req.get("files"), dict):
            sb.sync({str(k): str(v) for k, v in req["files"].items()})
        headers = req.get("headers") if isinstance(req.get("headers"), dict) else {}
        who = "preview" if req.get("who") == "preview" else "you"
        ex = sb.request(req.get("method"), req.get("path"), headers, req.get("body"), who=who)
        if s:
            s.last_activity = time.time()
            # The transcript keeps them, so the scorecard can say whether the user tested their own endpoints.
            s.log("http", ("(from their preview) " if who == "preview" else "") + backend.summary(ex, 120 if who == "preview" else 300))
        return self.send_json(ex)

    def api_backend_state(self, req):
        sb, _ = self.sandbox_for(req)
        return self.send_json(sb.state(int(req.get("log_since") or 0), int(req.get("ex_since") or 0)))

    def api_backend_restart(self, req):
        sb, _ = self.sandbox_for(req)
        if isinstance(req.get("files"), dict):
            sb.sync({str(k): str(v) for k, v in req["files"].items()})
        sb.restart()
        return self.send_json(sb.state(int(req.get("log_since") or 0), int(req.get("ex_since") or 0)))

    def api_practice_run(self, req):
        """Run practice Python, with the same limits as a round's Run, in a folder of its own."""
        code = req.get("code")
        if not isinstance(code, str):
            raise BadRequest("no code")
        with tempfile.TemporaryDirectory(prefix="practice-") as tmp:
            f = Path(tmp) / "solution.py"
            f.write_text(code)
            out, err, rc = run_capped(pyrun.command(f), tmp, 10)
        err = pyrun.clean(err)
        if rc is None:
            text = ((out + "\n") if out.strip() else "") + "Timed out after 10 seconds (infinite loop, or waiting on input?)."
        else:
            text = (out + (("\n" + err) if err else ""))[-RUN_TAIL:] or "(no output)"
        return self.send_json({"output": text, "ok": rc == 0})

    def api_stt_token(self, req):
        try:
            return self.send_json(voice.stt_token(str(req.get("service"))))
        except voice.VoiceError as e:
            return self.send_json({"error": str(e)}, 502)

    def api_tts(self, req):
        """Raw 16-bit mono PCM at voice.TTS_RATE, streamed as the vendor produces it."""
        service, name, text = str(req.get("service")), str(req.get("voice")), str(req.get("text") or "").strip()
        if not text or len(text) > 2000:
            raise BadRequest("text must be 1 to 2000 characters")
        chunks = voice.tts_chunks(service, name, text)
        try:
            first = next(chunks, b"")  # fail before the 200 is sent, so the page can fall back to another voice
        except voice.VoiceError as e:
            return self.send_json({"error": str(e)}, 502)
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("X-Sample-Rate", str(voice.TTS_RATE))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            self.wfile.write(first)
            for c in chunks:
                self.wfile.write(c)
                self.wfile.flush()
        except (OSError, voice.VoiceError):
            pass  # the user interrupted (the page dropped the request), or the vendor stopped mid-stream

    def api_bakeoff(self, req):
        """Save one bake-off run: the script the user read and what each engine heard, scored by word error rate."""
        results = req.get("results")
        if not isinstance(results, dict) or not isinstance(req.get("script"), str):
            raise BadRequest("need script and results")
        return self.send_json(bakeoff.save(req["script"], results))

    def api_start(self, req):
        mode = req.get("mode", "coding")
        retake = None
        if req.get("retake"):
            d = review.round_dir(req["retake"])
            retake = review.retake_brief(d) if d else None
            if not retake:
                raise BadRequest("That round has no problem to retake.")
            mode = retake["mode"]  # a retake is the same kind of round, whatever the sheet said
        if mode not in MODES:
            raise BadRequest("unknown mode")
        company = req.get("company") or None
        if company and company not in companies():
            company = None
        try:
            minutes = max(5, min(120, int(req.get("minutes") or MODES[mode]["minutes"])))
        except (TypeError, ValueError):
            raise BadRequest("minutes must be a number")
        unit = req.get("unit") or None
        if unit and not map_row(unit):
            unit = None
        problem = req.get("problem") if req.get("problem") in ("covered", "any", "company", "custom") else None
        if mode == "coding" and not problem:
            problem = "company" if company else ("covered" if not unit or unit_category(unit) else "unit")
        # One interview at a time: an earlier one still open was abandoned (tab closed or reloaded).
        for old in list(sessions.values()):
            retire(old, "abandoned: a new interview was started")
        editor = "nvim" if req.get("editor") == "nvim" and NVIM_OK else "coderpad"
        if mode == "backend" and backend.available():
            raise BadRequest(backend.available())
        shape = (retake or {}).get("shape") or req.get("shape")
        drill = req.get("drill") if req.get("drill") in DRILLS and mode == "coding" else None
        if drill and not req.get("minutes"):
            minutes = DRILLS[drill]["minutes"]
        s = Session(mode, company, minutes, (req.get("topic") or "").strip() or None, unit, problem, editor, retake, shape,
                    drill)
        sessions[s.id] = s
        return self.send_json({"sid": s.id, "mode": MODES[mode], "minutes": minutes, "dir": str(s.dir), "drill": s.drill,
                               "editor": s.editor, "keyterms": keyterms(s), "shape": s.shape,
                               "starters": {n: backend.STARTERS[n] for n in s.file_names()} if s.sandbox else None})

    def api_turn(self, req):
        s = sessions.get(req.get("sid"))
        if not s or s.ended:
            return self.send_json({"error": "no such session"}, 404)
        # Hold on to this interviewer: a restart below swaps s.interviewer, and the lock to release is this one's.
        iv = s.interviewer
        if not iv.lock.acquire(blocking=False):
            return self.send_json({"error": "busy"}, 409)
        try:
            s.last_activity = time.time()
            floor = floor_of(req)
            if floor:
                s.log("room", FLOOR[floor[0]][1].format(heard=floor[1]))
            began = spoken_from(req)
            for kind, text in turn_parts(req):
                extra = {}
                if kind == "speech" and began is not None:
                    # Clamped: never before the round, never after now, never twice for one turn's speech.
                    extra["t0"] = round(min(max(began - s.started, 0), time.time() - s.started), 1)
                    began = None
                s.log({"speech": "candidate", "typed": "typed", "event": "event"}[kind], text, **extra)
            if req.get("run"):
                s.log("run", str(req["run"])[:2000])
            message = s.compose(req)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            ts, said = TagStream(), []
            client = {"gone": False}

            def emit(kind, text):
                stub = ""
                if kind == "request":
                    # The interviewer tries their server, the way a real one says "let me send it an empty title".
                    # It goes through the room like their own requests, so both of them see it and its response.
                    if not s.sandbox:
                        return
                    method, path, headers, body = parse_request(text)
                    s.sandbox.sync(s.files() if s.term else s.sandbox.files)
                    ex = s.sandbox.request(method, path, headers, body, who="interviewer")
                    s.log("http", backend.summary(ex, 300))
                    kind, text = "request", f"{method} {path}"
                if kind in ("note-open", "pad-open", "request-open"):
                    if not "".join(said).strip():
                        return
                    kind = "quiet"  # a note or pad is being written after speech; the page stops waiting for words
                if kind == "say":
                    said.append(text)
                elif kind == "pad":
                    s.pad = (s.pad + "\n\n" if s.pad else "") + text
                    s.log("pad", text)
                    stub = s.pad_stub(text)
                elif kind == "note":
                    s.log("note", text)
                    return  # private: never sent to the browser
                if client["gone"]:
                    return
                try:
                    event = {"kind": kind, "text": text}
                    if kind == "pad" and stub:
                        event["stub"] = stub
                    self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                    self.wfile.flush()
                except OSError:
                    # The tab went away mid-reply. Keep draining the reply so the next turn starts clean.
                    client["gone"] = True

            try:
                for chunk in iv.turn(message):
                    for k, v in ts.feed(chunk):
                        emit(k, v)
                for k, v in ts.flush():
                    emit(k, v)
            except TurnTimeout:
                if not s.ended:
                    s.restart_interviewer()
                    emit("error", "The interviewer got stuck and was restarted. Say that again, or press Ctrl+Enter.")
            except Exception as e:
                # A session retired mid-turn (reload, new interview, shutdown) closed this process on purpose;
                # restarting it would leave an orphan nobody closes.
                if not s.ended:
                    s.restart_interviewer()
                    emit("error", f"The interviewer crashed ({e}) and was restarted. Say that again.")
            spoken = "".join(said).strip()
            if spoken:
                s.log("interviewer", spoken)
            emit("done", "")
        finally:
            iv.lock.release()

    def api_run(self, req):
        s = sessions.get(req.get("sid"))
        if not s:
            return self.send_json({"error": "no such session"}, 404)
        s.last_activity = time.time()
        f = s.dir / "run.py"
        f.write_text(s.code() if s.term else str(req.get("code", "")))
        out, err, code = run_capped(pyrun.command(f), s.dir, 10)
        err = pyrun.clean(err)
        if code is None:
            text = ((out + "\n") if out.strip() else "") + "Timed out after 10 seconds (infinite loop, or waiting on input?)."
        else:
            text = (out + (("\n" + err) if err else ""))[-RUN_TAIL:] or "(no output)"
        return self.send_json({"output": text})

    def live_session(self, req):
        s = sessions.get(req.get("sid"))
        if not s or s.ended:
            raise BadRequest("no such session")
        s.last_activity = time.time()
        return s

    def api_code(self, req):
        s = self.live_session(req)
        return self.send_json({"code": s.code(), "files": s.files() if s.mode == "backend" else None})

    def api_term_start(self, req):
        s = self.live_session(req)
        if not s.editor:
            raise BadRequest("this round has no editor")
        try:
            s.start_terminal(req.get("cols", 100), req.get("rows", 30))
        except (OSError, ValueError, TypeError) as e:
            return self.send_json({"error": f"could not start Neovim: {e}"}, 500)
        return self.send_json({"ok": True})

    def api_term_stream(self, req):
        """Neovim's screen output, as a never-ending stream of base64 chunks until nvim exits or the tab closes."""
        s = self.live_session(req)
        term = s.term
        if not term:
            raise BadRequest("Neovim isn't running")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        index = int(req.get("from") or 0)
        while True:
            chunks, index, alive = term.read_from(index)
            try:
                if chunks:
                    data = base64.b64encode(b"".join(chunks)).decode()
                    self.wfile.write(f"data: {json.dumps({'out': data, 'i': index})}\n\n".encode())
                elif alive:
                    self.wfile.write(b": keepalive\n\n")
                if not alive:
                    self.wfile.write(f"data: {json.dumps({'exit': True})}\n\n".encode())
                self.wfile.flush()
            except OSError:
                return  # the tab went away; nvim keeps running for a reload
            if not alive or s.ended:
                return

    def api_term_input(self, req):
        s = self.live_session(req)
        if s.term and isinstance(req.get("data"), str):
            s.term.write(req["data"].encode("utf-8", "surrogateescape"))
        return self.send_json({"ok": True})

    def api_term_resize(self, req):
        s = self.live_session(req)
        if s.term:
            try:
                s.term.resize(req.get("cols", 100), req.get("rows", 30))
            except (ValueError, TypeError):
                raise BadRequest("cols and rows must be numbers")
        return self.send_json({"ok": True})

    def api_end(self, req):
        s = sessions.pop(req.get("sid"), None)
        if not s:
            return self.send_json({"error": "no such session"}, 404)
        with s.interviewer.lock:  # let an in-flight turn finish first
            for key in ("code", "board", "notes"):
                if isinstance(req.get(key), str):
                    s.last[key] = req[key]
            if s.mode == "backend" and isinstance(req.get("files"), dict):
                s.last["files"] = {n: str(req["files"].get(n) or "") for n in s.file_names()}
            elif s.mode == "backend" and not s.term and s.sandbox.files:
                s.last["files"] = dict(s.sandbox.files)  # the browser didn't send them: the last code their server ran
            s.log("event", "interview ended")
            s.end()
        short = too_short(s)
        if short and not req.get("score_anyway"):
            # A round the user quit after a minute says nothing about their level; scoring it would only add a fake
            # "No hire" to the history /prep reads.
            (s.dir / "transcript.md").write_text(transcript_md(s, status=f"ended early ({short}); not scored"))
            return self.send_json({"scorecard": f"## Not scored\nEnded early ({short}): too short to score, and "
                                   "left out of your history. The transcript is saved.", "dir": str(s.dir), "scored": False})
        md = save_round(s)  # before answering: the round's files are on disk whatever happens to the scoring
        SCORING[s.dir] = time.time()
        threading.Thread(target=score_later, args=(s, md), daemon=True).start()
        return self.send_json({"scoring": True, "dir": str(s.dir), "id": s.dir.name})


# ---------- starting on demand ----------
# The Mock Room can be socket-activated (automation/mockroom.socket): systemd holds the port, and the first request
# (Pair on LeetCode, the app's window) starts this server, handing it the listening socket as fd 3. Started that way,
# it also exits after a long quiet spell, and the next request starts it again, so it costs nothing while unused.
IDLE_EXIT = int(os.environ.get("MOCKROOM_IDLE_EXIT", str(30 * 60)))
_last_request = time.time()


def busy_mark():
    global _last_request
    _last_request = time.time()


def activated_socket():
    """The listening socket systemd passed in, or None when started by hand."""
    if os.environ.get("LISTEN_PID") != str(os.getpid()) or os.environ.get("LISTEN_FDS") != "1":
        return None
    return socket.socket(fileno=3)


def quiet_now():
    """Nothing would be lost by exiting: no round, no scoring, no Pair or talk process, no answer key
    being written, no back-end server running, and no request for a long while."""
    return (time.time() - _last_request > IDLE_EXIT and not sessions and not SCORING and not pair.sessions
            and not talk._live and not review.WRITING and not coach.WRITING and not backend._loose)


def open_chrome(url):
    import launch  # the same window the desktop shortcut opens: Chrome or Edge in app mode
    launch.open_window(url)


def main():
    SESSIONS.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    # "?mode=coding&..." presets a round; "/bakeoff.html" opens another page.
    query = next((a for a in args if a.startswith(("?", "/"))), "")
    url = f"http://localhost:{PORT}/{query.lstrip('/')}"
    sock = activated_socket()
    try:
        if sock:
            server = ThreadingHTTPServer(sock.getsockname()[:2], Handler, bind_and_activate=False)
            server.socket.close()
            server.socket = sock
        else:
            server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        # Already running (a second `--open`): just open the page.
        print(f"Mock Room is already running on {url}")
        if "--open" in args:
            open_chrome(url)
        return
    server.daemon_threads = True
    if "--open" in args:
        threading.Timer(0.5, open_chrome, [url]).start()

    def reap():
        # A tab closed mid-interview never calls /api/end; free its process after 20 quiet minutes.
        while True:
            time.sleep(max(1, min(60, IDLE_EXIT // 4)))  # finer only when the idle limit is short (tests)
            for old in list(sessions.values()):
                if time.time() - old.last_activity > 20 * 60:
                    retire(old, "abandoned: no activity for 20 minutes")
            pair.reap()
            backend.reap()
            talk.reap()
            if sock and quiet_now():
                print("Mock Room: idle, exiting until the next request starts it again", flush=True)
                shutdown()

    threading.Thread(target=reap, daemon=True).start()

    def sweep_sets():
        # A one-off set goes the day after its until date (scripts/sets.py). The page already hides it at midnight;
        # this takes the folder away, keeping a line of what the user did in data/sets.jsonl.
        while True:
            try:
                gone = script("sets").sweep()
                if gone:
                    print(f"sets: removed {', '.join(gone)} (past their date)", flush=True)
            except Exception as e:
                print(f"sets: {e!r}", file=sys.stderr)
            time.sleep(60 * 60)

    threading.Thread(target=sweep_sets, daemon=True).start()

    def shutdown(*_):
        for s in list(sessions.values()):
            retire(s, "server stopped")
        pair.close_all()
        backend.close_all()  # the rounds' own servers stopped with them (Session.end)
        talk.close_all()
        for p in list(live_procs):
            p.kill()
        os._exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    print(f"Mock Room on {url}  (open it in Google Chrome; Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

"""Pair: help while the user practices on LeetCode, on their own subscription, through the Pair browser extension.

The extension (pair/extension) watches the LeetCode page: their code, their runs, how long the user has been idle. It calls
these routes when the user asks something, or when it decides the user's stuck. Each problem gets one long-lived Claude process,
as an interview does, so an answer costs one round trip and the conversation remembers which hints it already gave.

What the user looked up goes to data/pair.jsonl, so the syntax the user keeps reaching for becomes their own cheat sheet, and a
solve can be logged to data/log.tsv the way /prep log would, counting only real hints as hints.
"""
import datetime as dt
import getpass
import hashlib
import html
import json
import os
import re
import secrets
import sys
import tempfile
import threading
import time
from pathlib import Path

import solutions

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
PROMPT = ROOM / "prompts" / "pair.md"
# Overridable, like the journal, so a test server keeps its sessions out of their real folder.
SESSIONS = Path(os.environ.get("PAIR_SESSIONS") or PREP / "sessions" / "pair")
# PAIR_JOURNAL points a test run at a scratch file, so a stand-in's answers never reach their cheat sheet.
JOURNAL = Path(os.environ.get("PAIR_JOURNAL") or PREP / "data" / "pair.jsonl")

MODEL = os.environ.get("PAIR_MODEL", "sonnet")
# Answers are short and the user's waiting mid-thought, so speed beats deliberation; PAIR_EFFORT=medium if hints get sloppy.
EFFORT = os.environ.get("PAIR_EFFORT", "low")
IDLE_CLOSE = 30 * 60   # a problem left alone this long frees its process
MAX_LIVE = 3           # tabs beyond this close the least recently used problem's process
# Tabs share the saved attempt clock, so clocks only differ when two tabs open at the same moment, before either
# saved one; a few seconds covers that.
ATTEMPT_SLACK = 10
KINDS = ("ask", "hint", "stuck", "error", "wrong", "review")
MAX_CODE = 12000

# The extension's ID, fixed by the public key in pair/extension/manifest.json. Requests from that origin may use the
# Pair routes without the page token: no web page can send this Origin header, and the extension can't read the token.
EXTENSION_ID = "ehhbbkcebhapgadlmlhjegfmofgjcedm"
EXTENSION_ORIGIN = f"chrome-extension://{EXTENSION_ID}"

sessions = {}
lock = threading.Lock()
_make_process = None  # set by configure(): the server's Interviewer, so both share one way of running Claude


# Pair's tools (pair_tools.py, an MCP server): running a short Python program, to check an answer before giving it,
# and looking up code the user wrote for another problem (solutions.py). PAIR_TOOLS=0 turns them off.
TOOLS = os.environ.get("PAIR_TOOLS", "1") != "0"


def tool_flags():
    """The claude flags that give Pair its code runner, and nothing else."""
    if not TOOLS:
        return []
    # One config file per solutions file: a test server on this machine writes its own, never their real server's.
    tag = hashlib.sha1(str(solutions.STORE).encode()).hexdigest()[:8]
    cfg = Path(tempfile.gettempdir()) / f"pair-tools-{getpass.getuser()}-{tag}.json"
    # The solutions file goes along explicitly: a test server keeps its own, and the tool must read that one.
    env = {"PAIR_SOLUTIONS": str(solutions.STORE), "PYTHONUTF8": "1"}
    if os.environ.get("PAIR_BANK"):
        env["PAIR_BANK"] = os.environ["PAIR_BANK"]
    cfg.write_text(json.dumps({"mcpServers": {"pair": {"type": "stdio", "command": sys.executable,
                                                       "args": ["-X", "utf8", str(ROOM / "pair_tools.py")], "env": env}}}))
    return ["--mcp-config", str(cfg), "--allowedTools", "mcp__pair__run_python,mcp__pair__my_solutions"]


def configure(make_process):
    global _make_process
    _make_process = make_process


class PairError(Exception):
    pass


def html_text(s):
    """LeetCode's statement HTML as plain text a model reads well: code blocks kept, 10<sup>4</sup> as 10^4."""
    s = re.sub(r"<sup>(.*?)</sup>", r"^\1", s or "", flags=re.S)
    s = re.sub(r"<(br|/p|/li|/pre|/div)\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    # One blank line between paragraphs, none between list items.
    out = []
    for line in (l.strip() for l in s.split("\n")):
        if not line:
            if out and out[-1]:
                out.append("")
            continue
        if line.startswith("- ") and len(out) >= 2 and out[-1] == "" and out[-2].startswith("- "):
            out.pop()
        out.append(line)
    return "\n".join(out).strip()


class TagFilter:
    """Pull <takeaway>..</takeaway> and <hint/> out of a streamed answer, even when a tag straddles two chunks."""

    def __init__(self):
        self.buf, self.inside, self.takeaway, self.hint, self.solution = "", False, "", False, False

    def feed(self, chunk):
        self.buf += chunk
        out = []
        while self.buf:
            if self.inside:
                m = re.search(r"<\s*/\s*takeaway\s*>", self.buf, re.I)
                if not m:
                    break
                self.takeaway += self.buf[:m.start()]
                self.buf, self.inside = self.buf[m.end():], False
                continue
            i = self.buf.find("<")
            if i < 0:
                out.append(self.buf)
                self.buf = ""
                break
            if i:
                out.append(self.buf[:i])
                self.buf = self.buf[i:]
            m = re.match(r"<\s*(/?)\s*(takeaway|hint|solution)\s*(/?)\s*>", self.buf, re.I)
            if m:
                self.buf = self.buf[m.end():]
                if m.group(2).lower() == "hint":
                    self.hint = True
                elif m.group(2).lower() == "solution":
                    self.solution = self.hint = True
                elif not m.group(1) and not m.group(3):  # "<takeaway/>" opens nothing
                    self.inside = True
                continue
            # "<" might still become a tag ("<take", "<hint/"); wait for more, unless it can't (code like `a < b`).
            p = re.fullmatch(r"<\s*/?\s*([a-z]*)\s*/?\s*", self.buf, re.I)
            if p and len(self.buf) < 16 and any(t.startswith(p.group(1).lower()) for t in ("takeaway", "hint", "solution")):
                break
            out.append("<")
            self.buf = self.buf[1:]
        return "".join(out)

    def flush(self):
        if self.inside:  # the stream ended inside a takeaway: keep what it said
            self.takeaway += self.buf
            self.buf, self.inside = "", False
            return ""
        rest, self.buf = self.buf, ""
        return rest


def _number(v):
    try:
        return max(0, int(float(v)))
    except (TypeError, ValueError):
        return 0


def tally(slug, since):
    """Hints and questions already spent on this attempt, from the journal, so a process that was reaped after a long
    think (or a server restart) doesn't hand them a clean slate the user didn't earn."""
    level = hints = asks = 0
    if not JOURNAL.exists() or not since:
        return level, hints, asks
    for line in JOURNAL.read_text().splitlines():
        try:
            r = json.loads(line)
            at = dt.datetime.fromisoformat(r["at"]).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        if r.get("slug") != slug or at < since:
            continue
        asks += 1
        hints += bool(r.get("hint"))
        level = max(level, r.get("level") or 0)
    return level, hints, asks


class PairSession:
    def __init__(self, info, context, since=None):
        self.id = secrets.token_hex(6)
        self.slug = info["slug"]
        self.title = info.get("title") or self.slug
        self.difficulty = info.get("difficulty", "")
        self.context = context  # bank row, queue slot and last attempt, for the page and the prompt
        # level: hints given so far, 0 to 4; hints: answers that helped with the algorithm, for the practice log
        self.level, self.hints, self.asks = tally(self.slug, since)
        self.since = since  # the attempt this session belongs to (when the page's clock for it started)
        self.closed = False
        self.last_used = time.time()
        stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
        self.dir = SESSIONS / f"{stamp}-{re.sub(r'[^a-z0-9-]', '', self.slug)[:60]}-{self.id[:4]}"
        self.dir.mkdir(parents=True, exist_ok=True)
        prompt = self.dir / "system-prompt.md"
        prompt.write_text(PROMPT.read_text().replace("{problem}", problem_block(info, context)))
        self.proc = _make_process(prompt, self.dir / "claude.log")
        self.lock = threading.Lock()

    def message(self, req, kind):
        snap = [f'<snapshot language="{lang_name(req.get("lang"))}" minutes="{_number(req.get("minutes"))}" '
                f'runs="{_number(req.get("runs"))}" hints_given="{self.level}">']
        code = str(req.get("code") or "")[:MAX_CODE]
        snap.append(f"<code>\n{code}\n</code>" if code.strip() else "<code>(empty: they haven't written anything)</code>")
        run = req.get("run")
        if isinstance(run, dict) and run.get("status"):
            parts = [f'<last_run kind="{run.get("kind", "run")}" status="{run["status"]}">']
            for key, label in (("passed", "passed"), ("error", "error"), ("input", "input"), ("output", "their output"),
                               ("expected", "expected"), ("stdout", "their prints")):
                if run.get(key):
                    parts.append(f"{label}: {str(run[key])[:1500]}")
            snap.append("\n".join(parts) + "\n</last_run>")
        snap.append("</snapshot>")
        if kind == "hint":
            self.level = min(4, self.level + 1)
            ask = f'<request kind="hint" level="{self.level}">Next hint, please.</request>'
        else:
            q = str(req.get("question") or "").strip()[:1500]
            line = _number(req.get("line"))  # a question the user wrote as a comment on this line of their code
            where = f' line="{line}"' if line else ""
            ask = f'<request kind="{kind}"{where}>{q}</request>'
        return "\n".join(snap) + "\n" + ask

    def ask(self, req):
        """Yield ("text", chunk) as the answer streams, then ("meta", {...}). Raises PairError."""
        kind = req.get("kind")
        if kind not in KINDS:
            raise PairError(f"kind must be one of {', '.join(KINDS)}")
        if self.closed:
            raise PairError("Pair's session for this problem closed. Ask again.")
        if not self.lock.acquire(blocking=False):
            raise PairError("busy")
        try:
            self.last_used = time.time()
            level_before = self.level
            message = self.message(req, kind)
            f, said = TagFilter(), []
            try:
                for chunk in self.proc.turn(message):
                    if getattr(chunk, "tool", ""):  # Pair is running some code before it answers
                        yield "status", {"tool": chunk.tool}
                        continue
                    text = f.feed(chunk)
                    if text:
                        said.append(text)
                        yield "text", text
            except Exception as e:  # a dead or stuck process: start a fresh one for the next question
                self.level = level_before  # a hint that never arrived wasn't given
                if self.closed:  # closed on purpose mid-answer (the user moved on): no new process for a gone session
                    raise PairError("Pair's session for this problem closed.")
                self.restart()
                msg = str(e)
                if re.search(r"authenticat|oauth|log ?in", msg, re.I):
                    raise PairError("Claude Code is signed out. Run `claude auth login` in a terminal, then ask again.")
                raise PairError("Pair's Claude process stopped and restarted. Ask again.")
            rest = f.flush()
            if rest:
                said.append(rest)
                yield "text", rest
            self.asks += 1
            if f.hint or kind == "hint":
                self.hints += 1
            if f.solution:  # the user saw the whole solution: the log should say fail, as /prep log's rules do
                self.level = 4
            takeaway = re.sub(r"\s+", " ", f.takeaway).strip()[:200]
            answer = "".join(said).strip()
            journal({"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "slug": self.slug,
                     "title": self.title, "kind": kind, "level": self.level if kind == "hint" else None,
                     "lang": req.get("lang"), "question": str(req.get("question") or "")[:500],
                     "answer": answer[:4000], "takeaway": takeaway, "hint": f.hint or kind == "hint",
                     **({"level": 4, "solution": True} if f.solution else {})})
            yield "meta", {"takeaway": takeaway, "hint": f.hint or kind == "hint", "level": self.level,
                           "hints": self.hints}
        finally:
            self.lock.release()

    def restart(self):
        old = self.proc
        try:
            old.close()
        except Exception:
            pass
        try:
            self.proc = _make_process(self.dir / "system-prompt.md", self.dir / "claude.log")
        except OSError as e:  # claude went missing (mid-update, say): say so instead of failing every later ask
            raise PairError(f"Couldn't start Claude again ({e}).")

    def close(self):
        self.closed = True
        # Closing waits up to 5 s for the process to exit; the request that asked for it shouldn't.
        threading.Thread(target=self._close_proc, daemon=True).start()

    def _close_proc(self):
        try:
            self.proc.close()
        except Exception:
            pass


LANGS = {"python": "Python 3", "python3": "Python 3", "cpp": "C++", "java": "Java", "javascript": "JavaScript",
         "typescript": "TypeScript", "go": "Go", "golang": "Go", "rust": "Rust", "csharp": "C#", "c": "C",
         "kotlin": "Kotlin", "swift": "Swift", "ruby": "Ruby", "scala": "Scala", "php": "PHP", "mysql": "MySQL"}


def lang_name(lang):
    return LANGS.get(str(lang or "").lower(), str(lang or "unknown"))


def problem_block(info, context):
    on = " The user is solving it on NeetCode (neetcode.io), not LeetCode." if info.get("site") == "neetcode" else ""
    lines = [f"**{info.get('title') or info['slug']}** ({info.get('difficulty') or 'difficulty unknown'}), "
             f"{info.get('url') or 'https://leetcode.com/problems/' + info['slug'] + '/'}.{on}"]
    slot = context.get("queue")
    practice = context.get("practice") or {}
    if slot == "practice" and practice.get("mode") != "track":
        which = f"problem {practice['index']} of their unlabeled practice today" if practice.get("index") else "a problem from their unlabeled practice"
        lines.append(f"This is {which}: naming the pattern is the exercise, so don't name it, even in a stuck nudge, "
                     "before hint level 2. LeetCode's topic tags are left out below.")
    elif slot == "mixed":
        lines.append("This is their unlabeled mixed problem for the day: naming the pattern is the exercise, so don't "
                     "name it, even in a stuck nudge, before hint level 2. LeetCode's topic tags are left out below.")
    elif info.get("tags"):
        lines.append("Topics: " + ", ".join(map(str, info["tags"][:8])))
    if context.get("last"):
        last = context["last"]
        lines.append(f"The user logged this problem before: {last['result']} on {last['date']}.")
    loop = context.get("loop") or {}
    if loop.get("kind") == "again":
        when = f" on {loop['tripped_on']}" if loop.get("tripped_on") else ""
        lines.append(f"This is an **again**: it beat them{when} ({loop.get('how') or 'they needed hints'}), and today they "
                     "write it again from a blank editor"
                     + (", while it's fresh" if loop.get("fresh") else ", after re-reading the solution") + ". The point "
                     "is that they produce it themselves, so the hint ladder starts over at level 1 and climbs slower than "
                     "usual: first ask about the one thing that made it work last time (the observation, the invariant), "
                     "or have them trace the smallest example by hand, before stating anything.")
    elif loop.get("kind") == "next":
        lines.append(f"This is a **next**: the user just solved {loop.get('after') or 'a related problem'} alone the second time, "
                     "and this one is the same idea bent a little. When they're stuck, ask what this problem changes from "
                     "that one, and what in their old approach has to change with it; don't name the new twist outright "
                     "before hint level 2.")
    lines.append("\n" + html_text(info.get("statement", ""))[:8000])
    hints = [html_text(h) for h in (info.get("hints") or [])][:6]
    if hints:
        lines.append(f"\n{'NeetCode' if info.get('site') == 'neetcode' else 'LeetCode'}'s own hints, for calibrating your ladder (don't quote them unprompted):\n"
                     + "\n".join(f"- {h}" for h in hints))
    return "\n".join(lines)


def journal(row):
    try:
        with lock:
            with JOURNAL.open("a") as f:
                f.write(json.dumps(row) + "\n")
    except OSError as e:  # losing one cheat-sheet line mustn't lose the answer
        print(f"pair: couldn't write the journal: {e}", flush=True)


def notes(limit=12):
    """The recent takeaways, newest first, one per distinct fact: their cheat sheet of things the user had to look up."""
    if not JOURNAL.exists():
        return []
    seen, out = set(), []
    for line in reversed(JOURNAL.read_text().splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        t = (r.get("takeaway") or "").strip()
        if not t or t.lower() in seen:
            continue
        seen.add(t.lower())
        out.append({"takeaway": t, "question": r.get("question", ""), "title": r.get("title", ""),
                    "slug": r.get("slug", ""), "lang": r.get("lang", ""), "at": r.get("at", "")})
        if len(out) >= limit:
            break
    return out


def open_session(info, context, since=None):
    """The live session for this problem, or a new one (closing the least recently used beyond MAX_LIVE).

    Creation happens under the lock, so two opens for one problem (two tabs, or a question asked while the page is
    still opening) share one process instead of starting two."""
    stale = []
    with lock:
        for s in list(sessions.values()):
            if s.slug != info["slug"] or s.closed:
                continue
            # The same attempt (a reload, a second tab) keeps its session; a new attempt at the problem (after
            # logging it, or the next day) starts clean, conversation and hint count both. Two tabs opened at
            # once each start their own clock, so clocks within ATTEMPT_SLACK count as one attempt.
            if since is None or s.since is None or abs(s.since - since) < ATTEMPT_SLACK:
                s.last_used = time.time()
                s.context = context
                return s
            sessions.pop(s.id, None)
            stale.append(s)
        s = PairSession(info, context, since)
        sessions[s.id] = s
        # A session busy answering is never the one evicted.
        idle = sorted((x for x in sessions.values() if x is not s and not x.lock.locked()), key=lambda x: x.last_used)
        extra = idle[:max(0, len(sessions) - MAX_LIVE)]
        for old in extra:
            sessions.pop(old.id, None)
    for old in extra:
        old.close()
    for old in stale:  # a stale session still answering finishes that answer first
        threading.Thread(target=_close_when_idle, args=(old,), daemon=True).start()
    return s


def _close_when_idle(s):
    with s.lock:
        pass
    s.close()


def get(sid):
    return sessions.get(sid)


def close(sid):
    with lock:
        s = sessions.pop(sid, None)
    if s:
        s.close()


def reap():
    for s in list(sessions.values()):
        if time.time() - s.last_used > IDLE_CLOSE and not s.lock.locked():
            close(s.id)


def close_all():
    for sid in list(sessions):
        close(sid)

"""Going back over a round: its answer key, practice attempts, and retakes.

A scored editor round (coding, low-level design, front-end) gets an answer key written after its scorecard: the
reference solution for the exact problem that was on the pad, the requirements checked one by one against their
final code, and their bugs anchored to the lines where they show. It's `answer.json` in the round's folder.

Practice is the same problem again, alone, from a blank file: the page's editor and preview, and a check of each
attempt against the answer key's requirements and against the mistakes the user made the first time. Attempts are saved
in the round's `practice/` folder, so the report shows whether they're fixed.

A retake is the same problem as a new spoken round: the interviewer gets the pad's parts word for word, and the
scorer gets last time's mistakes to say which were fixed (see retake_brief).

The server wires this in with configure(); `python3 review.py answer <round>` writes an answer key from a shell.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import compat
import pyrun

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
PROMPTS = ROOM / "prompts"
SESSIONS = Path(os.environ.get("MOCKROOM_SESSIONS") or PREP / "sessions" / "mocks")
CLAUDE = os.environ.get("MOCKROOM_CLAUDE", "claude")
ANSWER_MODEL = os.environ.get("MOCKROOM_ANSWER_MODEL", "opus")
CHECK_MODEL = os.environ.get("MOCKROOM_CHECK_MODEL", "opus")
FLAGS = ["--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
TIMEOUT = 420

# The rounds whose work is code, and the language it's in.
EDITOR_MODES = {"coding": "python", "lld": "python", "frontend": "jsx", "backend": "ts"}
CODE_FILES = {"python": ("solution.py",), "jsx": ("App.jsx", "App.tsx")}
# A back-end round's files travel as one text, each file after the first opened by a marker line (backend.js splits it).
TS_FILES = ("server.ts", "App.tsx")
FILE_MARK = "// ===== {} ====="
NAME = re.compile(r"(\d{4}-\d{2}-\d{2})-(\d{6})-([a-z]+)(?:-[a-z0-9-]+)?")
MAX_CODE = 20000

# Set by configure(): the server's sandboxed runner, so an answer key's Python is checked the way their code runs.
run_capped = None


def configure(runner):
    global run_capped
    run_capped = runner


class ReviewError(Exception):
    pass


# ---------- reading a round ----------

def round_dir(name):
    """The folder for a round id from the page, or None. Ids are checked against the folder pattern, so a name from
    the page can never leave the sessions folder."""
    name = str(name or "")
    if not NAME.fullmatch(name):
        return None
    d = SESSIONS / name
    return d if d.is_dir() else None


def _read(d, name):
    try:
        return (d / name).read_text(errors="replace")
    except OSError:
        return ""


def meta(d):
    """round.json, written when the round starts (older rounds may not have one)."""
    try:
        m = json.loads(_read(d, "round.json") or "{}")
        return m if isinstance(m, dict) else {}
    except ValueError:
        return {}


def mode_of(d):
    m = NAME.fullmatch(d.name)
    return m.group(3) if m else ""


def lang_of(d):
    return EDITOR_MODES.get(mode_of(d))


def pad_parts(d):
    """What the interviewer put on the pad, one entry per addition, with when it appeared (seconds into the round)."""
    parts = []
    for line in _read(d, "events.jsonl").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("who") == "pad" and isinstance(e.get("text"), str) and e["text"].strip():
            parts.append({"t": e.get("t") or 0, "text": e["text"].strip()})
    if not parts:  # an older or hand-made folder: the transcript's Pad section, as one part
        m = re.search(r"^## Pad\n(.*?)\n## Transcript", _read(d, "transcript.md"), re.S | re.M)
        if m and m.group(1).strip():
            parts.append({"t": 0, "text": m.group(1).strip()})
    return parts


# The signature lines a problem puts on the pad ("def count_groups(n: int, edges: list[list[int]]) -> int:", or a
# class and its methods for a design problem), wherever they sit in the text.
_SIGNATURE = re.compile(r"^(\s*)(?:async\s+)?(def|class)\s+[A-Za-z_]\w*[^\n]*:\s*$")


# A line of real code inside a definition on the pad, as opposed to the prose, examples and ASCII trees around it:
# what tells a given helper (a TreeNode with its __init__ written out) from a signature the user's meant to fill in.
# Deliberately narrow: an example line indented under a signature ("add(2, 3) == 5", "Input: nums") isn't code.
_CODE_LINE = re.compile(r"^\s*(?:self\.|return\b|if |elif |else:|for |while |try:|except\b|finally:|with |raise\b|"
                        r"pass\b|yield\b|#|[A-Za-z_][\w.\[\]]*\s*[-+*/]?=(?!=))")


def _indent(line):
    return len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())


def _definition(lines, i):
    """The definition starting at lines[i] (a signature): (index after it, node). Its body is the more-indented code
    below it, blank lines included, up to the first line that's less indented or isn't code."""
    m = _SIGNATURE.match(lines[i])
    node = {"line": lines[i], "indent": _indent(lines[i]), "kind": m.group(2), "items": []}
    j = i + 1
    while j < len(lines):
        line = lines[j]
        if not line.strip():
            j += 1
            continue
        if _indent(line) <= node["indent"]:
            break
        if _SIGNATURE.match(line):
            j, child = _definition(lines, j)
            node["items"].append(child)
        elif _CODE_LINE.match(line):
            node["items"].append(line)
            j += 1
        else:
            break
    return j, node


def _emit(node, base, out):
    """A definition as starter code: what the pad wrote out (a given helper) stays as written; a bare signature gets
    `pass`, which is theirs to replace."""
    out.append(" " * (node["indent"] - base) + node["line"].strip())
    for k, item in enumerate(node["items"]):
        if isinstance(item, dict):
            if k and node["kind"] == "class":
                out.append("")  # a blank line between methods, as LeetCode's starter code has
            _emit(item, base, out)
        else:
            out.append(" " * (_indent(item) - base) + item.strip())
    # Comments alone aren't a body: Python needs a statement there.
    if not any(isinstance(it, dict) or not it.strip().startswith("#") for it in node["items"]):
        out.append(" " * (node["indent"] - base + 4) + "pass")


def stub_from_pad(text):
    """The starter code LeetCode would give, from the pad: "" when it has no signature.

    Each signature gets a `pass` body; a class keeps its methods. A definition the pad writes out in full, like the
    TreeNode or ListNode a problem gives, is copied as written, since the user uses it rather than writes it (LeetCode
    defines those for you). Each top-level definition starts at the left margin, however the pad indented it."""
    lines = str(text or "").splitlines()
    out, i = [], 0
    while i < len(lines):
        if not _SIGNATURE.match(lines[i]):
            i += 1
            continue
        i, node = _definition(lines, i)
        if out:
            out.append("")
        _emit(node, node["indent"], out)
    return "\n".join(out) + "\n" if out else ""


def first_stub(parts):
    """The stub from the first pad part that has a signature (a follow-up's new one doesn't replace the start)."""
    for p in parts:
        stub = stub_from_pad(p["text"] if isinstance(p, dict) else p)
        if stub:
            return stub
    return ""


def join_files(files):
    parts = []
    for i, (name, text) in enumerate(files):
        parts.append(text.rstrip("\n") if i == 0 else FILE_MARK.format(name) + "\n" + text.rstrip("\n"))
    return "\n\n".join(parts) + "\n"


def final_code(d):
    lang = lang_of(d)
    if lang == "ts":
        files = [(n, _read(d, n)) for n in TS_FILES if _read(d, n).strip()]
        return join_files(files) if files else ""
    for name in CODE_FILES.get(lang, ()):
        text = _read(d, name)
        if text.strip():
            return text
    m = re.search(r"^## Final code\n```\w*\n(.*?)\n```", _read(d, "transcript.md"), re.S | re.M)
    return m.group(1) if m else ""


def scorecard_summary(text):
    m = re.search(r"```json\s*(\{.*?\})\s*```", text or "", re.S)
    try:
        out = json.loads(m.group(1)) if m else {}
        return out if isinstance(out, dict) else {}
    except ValueError:
        return {}


def card_section(card, label):
    """The text of one '**Label:**' section of a scorecard, up to the next label."""
    m = re.search(rf"^\*\*{re.escape(label)}:?\*\*:?(.*?)(?=^\*\*[^*\n]{{2,40}}:?\*\*|^```json|\Z)", card or "", re.S | re.M)
    return m.group(1).strip() if m else ""


def fmt_t(seconds):
    s = int(seconds or 0)
    return f"{s // 60}:{s % 60:02d}"


# ---------- the environment the code runs in ----------

def fake_api_source():
    """The fake backend the front-end preview runs (static/app.js, between its fake-api markers), so the answer key
    is written against the same data and failure rate the user had."""
    text = (ROOM / "static" / "app.js").read_text()
    m = re.search(r"// fake-api:start\n(.*?)// fake-api:end", text, re.S)
    # It lives inside a template literal there, so its backslashes are doubled.
    return m.group(1).replace("\\\\", "\\").strip() if m else "(the fake backend's source wasn't found)"


def environment(lang, shape=None, judging=False):
    """What runs the code, for the model writing the answer key, or (judging=True) for the one checking their code."""
    if lang == "ts":
        schema = "\n".join(l for l in (ROOM / "backend" / "seed.sql").read_text().splitlines()
                           if not l.startswith(("INSERT", "--")) and l.strip())
        out = ("`server.ts` runs on Node 22 with TypeScript type stripping (no enums, no namespaces, no parameter "
               "properties; type-only imports need `import type`), as an ES module, with Express 5 (`import express "
               "from \"express\"`; async handlers' errors reach the error middleware by themselves). The database is "
               "SQLite in memory through node:sqlite: `import { db } from \"./db.ts\"`, then "
               "`db.prepare(sql).get(...)` (one row or undefined), `.all(...)` (rows), `.run(...)` ({ changes, "
               "lastInsertRowid }), and `db.exec(sql)`. It starts from this sample data on every start:\n```sql\n"
               + schema + "\n```\nThe server must call `app.listen(...)` (any port works). No other npm packages.")
        if shape == "fullstack":
            out += ("\n\nIt's a full-stack round: the answer has two files. Write `server.ts` first, then a line "
                    "`// ===== App.tsx =====`, then `App.tsx`: a React 18 front end with `function App()` (hooks are in "
                    "scope; no imports), rendered in a dark preview (#0e0e13), whose `fetch(\"/...\")` and "
                    "`api.get/post/put/patch/delete(\"/...\")` calls go to that server. In `fixes`, `match` lines may "
                    "come from either file.")
        else:
            out += "\n\nIt's an API-only round: the answer is `server.ts` alone."
        return out
    if lang == "jsx":
        return (
            "The code runs in a sandboxed iframe: React 18 (the UMD build), Babel with the TypeScript (TSX) and React "
            "presets, and Tailwind 3 from its CDN. Before the code is evaluated, `useState, useEffect, useRef, useMemo, "
            "useCallback, useReducer, useContext, createContext, Fragment` are taken from React, and `api` is a "
            "global. Define `function App()`; it's rendered as `<App />`. No imports, no exports, no other libraries. "
            "Write plain JSX (types are optional). The page is dark (#0e0e13 background, light text): keep styling "
            "minimal, with a few Tailwind classes, and make sure text stays readable on dark.\n\n"
            "`api` is this fake backend:\n```js\n" + fake_api_source() + "\n```")
    runs = ("One file, run as `python3 -I solution.py` (Python 3.12 or newer, standard library only) with a "
            f"10-second limit and the recursion limit raised to {pyrun.RECURSION_LIMIT:,}, as LeetCode's judge allows deep "
            "recursion: a recursive solution as deep as the constraints allow is fine.")
    if judging:
        # Their code is judged the way LeetCode judges a submission, and nothing else about the file counts.
        return (runs + " Their code is judged the way LeetCode judges a submission: the function (or classes) the "
                "problem asks for, called on every valid input within the constraints, must return the right answer "
                "fast enough for the largest ones. Nothing else in the file counts for or against them: calls at the "
                "bottom, prints, asserts, a `__main__` block, or none of them. Never ask for tests, prints or a "
                "`__main__` block, and never fault the signature's spelling if the function works.")
    return (runs + " Define what the problem asks for (a function, or classes for a design problem), then end with an "
            "`if __name__ == \"__main__\":` block that checks it with `assert`s on the pad's examples and on the edge "
            "cases that matter, and finally prints `all tests passed`. That block is the room's own check of your "
            "answer key, not something the candidate is expected to write: they never see it. If the file fails or doesn't print "
            "that line, the answer key is rejected.")


# The answer key's own self-check, which the user never sees: everything from its `if __name__ == "__main__":` line on.
_MAIN = re.compile(r"""^if\s+__name__\s*==\s*["']__main__["']\s*:.*""", re.M | re.S)


def solution_only(code, lang="python"):
    """The reference as they'd submit it on LeetCode: the answer key's code without its self-check."""
    return (_MAIN.sub("", code).rstrip() + "\n") if lang == "python" and code else code


def fence(lang):
    return {"jsx": "jsx", "ts": "ts"}.get(lang, "python")


# ---------- calling Claude ----------

def run_json(system, payload, schema, model):
    """One headless Claude call that must answer in `schema`. Returns the parsed object or raises ReviewError."""
    try:
        with compat.text_file(system) as prompt:
            cmd = [*compat.command(CLAUDE), "-p", "--output-format", "json", "--model", model, *FLAGS,
                   "--system-prompt-file", prompt, "--json-schema", json.dumps(schema)]
            p = subprocess.run(cmd, input=payload, capture_output=True, text=True, timeout=TIMEOUT,
                               cwd=tempfile.gettempdir())
    except FileNotFoundError:
        raise ReviewError("the claude command isn't on PATH")
    except subprocess.TimeoutExpired:
        raise ReviewError(f"Claude took longer than {TIMEOUT // 60} minutes")
    out = (p.stdout or "").strip()
    try:
        res = json.loads(out.splitlines()[-1]) if out else {}
    except ValueError:
        res = {}
    if res.get("is_error") or p.returncode or not res:
        text = (res.get("result") or p.stderr or out or "claude exited with an error").strip()
        if re.search(r"not logged in|please run /login|oauth session expired|failed to authenticate", text, re.I):
            raise ReviewError("Claude Code is signed out. Run `claude auth login`, then try again.")
        raise ReviewError(text[:300])
    data = res.get("structured_output")
    if not isinstance(data, dict):
        raise ReviewError("Claude didn't return the expected structure")
    return data


def _str(v, limit=4000):
    return v.strip()[:limit] if isinstance(v, str) else ""


def _items(v, keys, limit=40):
    """A list of dicts with string fields `keys`, dropping anything malformed."""
    out = []
    for it in v if isinstance(v, list) else []:
        if isinstance(it, dict):
            out.append({k: (it.get(k) if k == "part" and isinstance(it.get(k), int) else _str(it.get(k)))
                        for k in keys})
    return out[:limit]


# ---------- the answer key ----------

STATUS = ["met", "partly", "missed", "not_reached"]
ANSWER_SCHEMA = {
    "type": "object",
    "required": ["title", "approach", "plan", "code", "notes", "requirements", "fixes", "complexity", "followups"],
    "properties": {
        "title": {"type": "string"},
        "approach": {"type": "string"},
        "plan": {"type": "array", "items": {"type": "string"}},
        "code": {"type": "string"},
        "notes": {"type": "array", "items": {"type": "object", "required": ["match", "text"], "properties": {
            "match": {"type": "string"}, "text": {"type": "string"}}}},
        "requirements": {"type": "array", "items": {"type": "object",
                                                    "required": ["requirement", "part", "how", "yours", "note"],
                                                    "properties": {
            "requirement": {"type": "string"}, "part": {"type": "integer"}, "how": {"type": "string"},
            "yours": {"type": "string", "enum": STATUS}, "note": {"type": "string"}}}},
        "fixes": {"type": "array", "items": {"type": "object", "required": ["match", "problem", "fix"], "properties": {
            "match": {"type": "string"}, "problem": {"type": "string"}, "fix": {"type": "string"}}}},
        "complexity": {"type": "string"},
        "followups": {"type": "array", "items": {"type": "object", "required": ["question", "answer"], "properties": {
            "question": {"type": "string"}, "answer": {"type": "string"}}}},
    },
}

_lock = threading.Lock()
WRITING = set()  # round folders whose answer key is being written now


def answer_file(d):
    return d / "answer.json"


def load_answer(d):
    try:
        a = json.loads(_read(d, "answer.json") or "null")
        return a if isinstance(a, dict) and a.get("code") else None
    except ValueError:
        return None


def answer_state(d):
    """Where the round's answer key stands: ready (with it), writing, failed (with why), missing, or none (a round
    that has no code to key)."""
    a = load_answer(d)
    if a:
        return {"status": "ready", **a, "code": solution_only(a["code"], a.get("lang") or lang_of(d))}
    if d in WRITING:
        return {"status": "writing"}
    if not lang_of(d) or not pad_parts(d):
        return {"status": "none"}
    err = _read(d, "answer.error").strip()
    return {"status": "failed", "error": err} if err else {"status": "missing"}


def transcript_dialog(d):
    """The conversation without the pad (sent separately) and without the header, which repeats what's below."""
    md = _read(d, "transcript.md")
    m = re.search(r"^## Transcript\n(.*?)(?=^## Final |\Z)", md, re.S | re.M)
    body = m.group(1) if m else md
    return "\n".join(l for l in body.splitlines() if "**(pad):**" not in l).strip()


def parts_md(parts):
    return "\n\n".join(f"### Part {i} (on the pad at {fmt_t(p['t'])})\n```\n{p['text']}\n```"
                       for i, p in enumerate(parts, 1))


def answer_payload(d, reference=None):
    # No scorecard: the key is written before the round is scored, and the scorer reads its judgments of their code,
    # so they must be the key's own.
    lang = lang_of(d)
    head = _read(d, "transcript.md").split("\n## ", 1)[0]
    code = final_code(d)[:MAX_CODE]
    out = [head.strip(), "## The problem, as it went on the pad", parts_md(pad_parts(d)),
           "## The conversation", transcript_dialog(d),
           f"## Their final code\n```{fence(lang)}\n{code or '(they wrote no code)'}\n```"]
    if reference:
        out.append("## The reference solution from the first time this problem was given\nKeep it as the reference "
                   "unless it's wrong; the fixes and the `yours` judgments are about their code in this round.\n"
                   f"```{fence(lang)}\n{reference}\n```")
    return "\n\n".join(out)


def verify_python(code):
    """Run an answer key's Python the way their code runs. Returns (passed, output)."""
    if not run_capped:
        return None, ""
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "solution.py"
        f.write_text(code)
        out, err, rc = run_capped(pyrun.command(f), tmp, 10)
        err = pyrun.clean(err)
    text = (out + ("\n" + err if err else "")).strip()
    if rc is None:
        return False, (text + "\n" if text else "") + "Timed out after 10 seconds."
    return rc == 0 and "all tests passed" in out, text[-3000:]


def verify_server(code):
    """Start an answer key's server the way theirs runs, and check that it comes up. Returns (started, its log)."""
    import backend  # noqa: E402  (the server imports this module too; this keeps the import one-way at load time)
    files = split_files(code)
    with tempfile.TemporaryDirectory(prefix="answer-server-") as tmp:
        sb = backend.Sandbox(Path(tmp) / "app")
        sb.sync({k: v for k, v in files.items() if k == "server.ts"})
        status = sb.ensure()
        if status == "running":
            ex = sb.request("GET", "/__room_probe__")  # any answer at all means Express is serving
            ok = ex.get("status", 0) > 0
        else:
            ok = False
        log = "\n".join(l["text"] for l in sb.log_since(0))[-3000:]
        sb.stop(quiet=True)
    return ok, log


def split_files(code):
    """The inverse of join_files: {name: text}, the first file being server.ts."""
    out, name, buf = {}, TS_FILES[0], []
    for line in code.splitlines():
        m = re.fullmatch(r"// ===== ([\w.-]+) =====", line.strip())
        if m:
            out[name] = "\n".join(buf).strip() + "\n"
            name, buf = m.group(1), []
            continue
        buf.append(line)
    out[name] = "\n".join(buf).strip() + "\n"
    return out


def clean_answer(a):
    return {
        "title": _str(a.get("title"), 80), "approach": _str(a.get("approach")),
        "plan": [_str(x, 400) for x in a.get("plan") or [] if _str(x)][:10],
        "code": _str(a.get("code"), MAX_CODE),
        "notes": _items(a.get("notes"), ("match", "text"), 10),
        "requirements": [r for r in _items(a.get("requirements"), ("requirement", "part", "how", "yours", "note"))
                         if r["requirement"]],
        "fixes": _items(a.get("fixes"), ("match", "problem", "fix"), 10),
        "complexity": _str(a.get("complexity"), 1000),
        "followups": _items(a.get("followups"), ("question", "answer"), 6),
    }


def write_answer(d):
    """Write the round's answer key (about a minute). Raises ReviewError; leaves answer.json only when it's good."""
    lang = lang_of(d)
    if not lang or not pad_parts(d):
        raise ReviewError("this round has no coding problem to write an answer key for")
    original = round_dir(meta(d).get("retake_of"))
    reference = (load_answer(original) or {}).get("code") if original else None
    system = (PROMPTS / "answer.md").read_text() + "\n" + environment(lang, meta(d).get("shape"))
    payload = answer_payload(d, reference)
    a = clean_answer(run_json(system, payload, ANSWER_SCHEMA, ANSWER_MODEL))
    if not a["code"]:
        raise ReviewError("the answer key came back without code")
    verified, output = None, ""
    check = verify_python if lang == "python" else verify_server if lang == "ts" else None
    if check:
        verified, output = check(a["code"])
        if verified is False:  # one more try, shown exactly what failed
            retry = (payload + f"\n\n## Your first answer key failed when the room ran it\n```python\n{a['code']}\n```"
                     f"\nOutput:\n```\n{output}\n```\nWrite the whole answer key again with the code fixed (and "
                     "anything else that depended on the bug).")
            b = clean_answer(run_json(system, retry, ANSWER_SCHEMA, ANSWER_MODEL))
            if b["code"]:
                a = b
                verified, output = check(a["code"])
    a.update({"lang": lang, "verified": verified, "check_output": output, "model": ANSWER_MODEL,
              "written": dt.datetime.now().isoformat(timespec="seconds")})
    tmp = answer_file(d).with_suffix(".tmp")
    tmp.write_text(json.dumps(a, indent=1))
    os.replace(tmp, answer_file(d))
    (d / "answer.error").unlink(missing_ok=True)
    return a


def start_answer(d, force=False):
    """Write the answer key in the background; a second call while one is being written does nothing."""
    with _lock:
        if d in WRITING or (load_answer(d) and not force):
            return
        WRITING.add(d)

    def work():
        try:
            write_answer(d)
        except Exception as e:  # anything at all: the page shows it and offers to try again
            (d / "answer.error").write_text(str(e) or type(e).__name__)
            print(f"answer key for {d.name}: {e}", file=sys.stderr)
        finally:
            with _lock:
                WRITING.discard(d)

    threading.Thread(target=work, daemon=True).start()


# ---------- the objective check ----------
# Before a round is scored, their final code is checked against its answer key: the key's requirement-by-requirement
# reading of their code, and for Python, the key's own tests run on their code (judge_harness.py), one at a time, in the
# room's sandbox. The scorer reads the result as ground truth for what their code does. Saved as check.json.

def api_names(d):
    """The names the problem asks them to define: the def and class lines the pad gave."""
    out = []
    for p in pad_parts(d):
        for line in p["text"].splitlines():
            m = re.match(r"^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)", line)
            if m and _SIGNATURE.match(line) and m.group(1) not in out:
                out.append(m.group(1))
    return out


def run_key_tests(d, answer):
    """The answer key's tests on their final code: {"tests": [...], "load_error", "missing"}, or None if they
    couldn't run (no runner, no verified key, not Python)."""
    if not run_capped or (answer.get("lang") or lang_of(d)) != "python" or answer.get("verified") is not True:
        return None
    candidate = final_code(d)
    if not candidate.strip():
        return {"tests": [], "load_error": "they wrote no code", "missing": api_names(d)}
    with tempfile.TemporaryDirectory(prefix="key-tests-") as tmp:
        t = Path(tmp)
        (t / "candidate.py").write_text(candidate)
        (t / "reference.py").write_text(answer["code"])
        (t / "api.json").write_text(json.dumps(api_names(d)))
        cmd = pyrun.command(ROOM / "judge_harness.py") + ["candidate.py", "reference.py", "api.json", "result.json"]
        out, err, rc = run_capped(cmd, tmp, 45)
        try:
            return json.loads((t / "result.json").read_text())
        except (OSError, ValueError):
            why = "timed out" if rc is None else (pyrun.clean(err).strip().splitlines() or ["no result"])[-1]
            return {"tests": [], "load_error": f"the test run failed: {why}"[:300], "missing": []}


def write_check(d):
    """check.json for a round whose answer key exists: the key's verdict on each requirement, and its tests' results
    on their code. Returns it, or None without a key."""
    a = load_answer(d)
    if not a:
        return None
    c = {"verified": a.get("verified"),
         "requirements": [{k: r.get(k) for k in ("requirement", "yours", "note")} for r in a.get("requirements") or []],
         "tests": run_key_tests(d, a),
         "written": dt.datetime.now().isoformat(timespec="seconds")}
    (d / "check.json").write_text(json.dumps(c, indent=1))
    return c


def load_check(d):
    try:
        c = json.loads(_read(d, "check.json") or "null")
        return c if isinstance(c, dict) else None
    except ValueError:
        return None


def check_md(c):
    """The objective check, as the scorer reads it."""
    if not c:
        return ""
    out = ["## Objective check of their final code",
           "Written before scoring, from a reference solution "
           + ("that was verified by running its own tests." if c.get("verified") else
              "that couldn't be verified by running it, so treat its judgments as a careful reading, not proof.")]
    t = c.get("tests")
    if t:
        counted = [x for x in t["tests"] if x["status"] != "skipped"]
        passed = sum(1 for x in counted if x["status"] == "passed")
        if t.get("load_error"):
            out.append(f"Loading their file: {t['load_error']}")
        if t.get("missing"):
            out.append("They never defined: " + ", ".join(f"`{n}`" for n in t["missing"]))
        if counted:
            out.append(f"The reference's tests, run on their code: **{passed} of {len(counted)} passed**.")
            for x in counted:
                if x["status"] != "passed":
                    src = x["src"] if len(x["src"]) <= 300 else x["src"][:300] + "…"
                    out.append(f"- {x['status']}: `{' '.join(src.split())}`: {x['detail']}")
        skipped = len(t["tests"]) - len(counted)
        if skipped:
            out.append(f"({skipped} test{'s' if skipped != 1 else ''} of the reference's own helpers skipped.)")
    reqs = c.get("requirements") or []
    if reqs:
        out.append("The requirements, judged against their final code with the reference in hand:")
        out += [f"- [{r.get('yours')}] {r.get('requirement')}: {r.get('note')}" for r in reqs]
    return "\n".join(out)


# ---------- practice ----------

CHECK_SCHEMA = {
    "type": "object",
    "required": ["summary", "requirements", "repeated", "fixes", "next"],
    "properties": {
        "summary": {"type": "string"},
        "requirements": {"type": "array", "items": {"type": "object", "required": ["requirement", "status", "note"],
                                                    "properties": {
            "requirement": {"type": "string"}, "status": {"type": "string", "enum": ["met", "partly", "missed"]},
            "note": {"type": "string"}}}},
        "repeated": {"type": "array", "items": {"type": "object", "required": ["mistake", "status", "note"],
                                                "properties": {
            "mistake": {"type": "string"}, "status": {"type": "string", "enum": ["fixed", "repeated", "not_reached"]},
            "note": {"type": "string"}}}},
        "fixes": {"type": "array", "items": {"type": "object", "required": ["match", "problem", "fix"], "properties": {
            "match": {"type": "string"}, "problem": {"type": "string"}, "fix": {"type": "string"}}}},
        "next": {"type": "string"},
    },
}


def practice_dir(d):
    return d / "practice"


def attempts(d):
    """Practice attempts on this round's problem, oldest first."""
    out = []
    for f in sorted(practice_dir(d).glob("*.json")) if practice_dir(d).is_dir() else []:
        try:
            a = json.loads(f.read_text())
        except (ValueError, OSError):
            continue
        r = a.get("result") or {}
        reqs = r.get("requirements") or []
        out.append({"id": f.stem, "at": a.get("at"), "seconds": a.get("seconds"), "start": a.get("start"),
                    "met": sum(1 for x in reqs if x.get("status") == "met"), "total": len(reqs),
                    "repeated": sum(1 for x in r.get("repeated") or [] if x.get("status") == "repeated"),
                    "summary": r.get("summary", "")})
    return out


def first_mistakes(d, answer):
    """What the user got wrong in the round itself: the answer key's fixes, plus the scorecard's fix-first."""
    out = [f"{f['problem']} (at `{f['match']}`)" for f in answer.get("fixes") or [] if f.get("problem")]
    fix_first = scorecard_summary(_read(d, "scorecard.md")).get("fix_first")
    if isinstance(fix_first, str) and fix_first:
        out.append("The scorecard's fix-first: " + fix_first)
    return out


def check_attempt(d, code, seconds, start, peeked=False):
    """Check one practice attempt against the answer key and their first-time mistakes; save it with its result."""
    lang = lang_of(d)
    answer = load_answer(d)
    if not lang or not answer:
        raise ReviewError("the answer key isn't written yet")
    code = str(code or "")[:MAX_CODE]
    if not code.strip():
        raise ReviewError("there's no code to check yet")
    prior = attempts(d)
    reqs = "\n".join(f"{i}. {r['requirement']}" for i, r in enumerate(answer["requirements"], 1))
    mistakes = "\n".join(f"- {m}" for m in first_mistakes(d, answer)) or "- (none recorded)"
    payload = "\n\n".join([
        "## The problem", parts_md(pad_parts(d)),
        "## The answer key's requirements (check these, in this order, with this wording)", reqs,
        f"## The reference solution\n```{fence(lang)}\n{solution_only(answer['code'], lang)}\n```",
        "## Their mistakes the first time (in the mock interview)", mistakes,
        ("## Their previous practice attempt\n" + (prior[-1]["summary"] or "(no summary)")) if prior else
        "## This is their first practice attempt",
        f"## Their code now ({ {'blank': 'started from a blank file', 'carried': 'a draft they started on an earlier day'}.get(start, 'started from their interview code')}"
        f", {fmt_t(seconds)} in)\n```{fence(lang)}\n{code}\n```"])
    system = (PROMPTS / "practice-check.md").read_text() + "\n" + environment(lang, meta(d).get("shape"), judging=True)
    r = run_json(system, payload, CHECK_SCHEMA, CHECK_MODEL)
    result = {
        "summary": _str(r.get("summary"), 1000),
        "requirements": [x for x in _items(r.get("requirements"), ("requirement", "status", "note")) if x["requirement"]],
        "repeated": [x for x in _items(r.get("repeated"), ("mistake", "status", "note")) if x["mistake"]],
        "fixes": _items(r.get("fixes"), ("match", "problem", "fix"), 10),
        "next": _str(r.get("next"), 600),
    }
    practice_dir(d).mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    ext = "py" if lang == "python" else "jsx"
    (practice_dir(d) / f"{stamp}.{ext}").write_text(code)
    try:
        secs = max(0, int(seconds or 0))
    except (TypeError, ValueError):
        secs = 0
    # How it started decides whether it can count as a redo from blank (scripts/lessons.py): only "blank" does, and
    # only with the answer key closed.
    record = {"at": dt.datetime.now().isoformat(timespec="seconds"), "seconds": secs,
              "start": start if start in ("mine", "carried") else "blank", "peeked": bool(peeked), "result": result}
    (practice_dir(d) / f"{stamp}.json").write_text(json.dumps(record, indent=1))
    return {**record, "attempts": attempts(d)}


# ---------- retakes ----------

def retake_brief(d):
    """What a retake of round `d` needs: the round's settings and pad parts for the interviewer, and how it went for
    the scorer. None when the round has no problem on its pad to give again."""
    parts = pad_parts(d)
    if not parts:
        return None
    card = _read(d, "scorecard.md")
    s = scorecard_summary(card)
    m = meta(d)
    when = dt.datetime.strptime(d.name[:17], "%Y-%m-%d-%H%M%S")
    return {"id": d.name, "mode": mode_of(d), "date": when.strftime("%b %-d"), "parts": parts,
            "company": m.get("company"), "minutes": m.get("minutes"), "unit": m.get("unit"), "shape": m.get("shape"),
            "problem": m.get("problem"), "verdict": s.get("verdict") if isinstance(s.get("verdict"), str) else None,
            "fix_first": s.get("fix_first") if isinstance(s.get("fix_first"), str) else None,
            "evidence": card_section(card, "Evidence"), "answer": load_answer(d)}


def retake_interviewer_md(b):
    """The interviewer's instructions for a retake: the same problem, word for word, part by part."""
    def heading(i, p):
        when = "put it on the pad at the start" if i == 1 else f"last time it went up at {fmt_t(p['t'])}"
        return f"### Part {i} ({when})\n{p['text']}"

    parts = "\n\n".join(heading(i, p) for i, p in enumerate(b["parts"], 1))
    return ("## The problem for this round is fixed\nGive exactly this problem, word for word, in these parts: part "
            "1 on the pad at the start, each later part when the candidate is ready for it, the way the round type's arc says. "
            "Don't rephrase the parts, don't add parts, and don't mention any earlier attempt. Run the rest of the "
            "interview as you normally would.\n\n" + parts)


def retake_scorer_md(b):
    out = [f"## This round is a retake\nThe candidate did this same problem in a mock on {b['date']} and got "
           f"{b['verdict'] or 'no verdict'}."]
    if b.get("fix_first"):
        out.append(f"That scorecard's fix-first: {b['fix_first']}")
    if b.get("evidence"):
        out.append("That scorecard's evidence:\n" + b["evidence"])
    fixes = (b.get("answer") or {}).get("fixes") or []
    if fixes:
        out.append("The bugs in their final code that time:\n" + "\n".join(f"- {f['problem']}" for f in fixes))
    out.append("Score this round on its own evidence. Then, just before the json block, add a section "
               "**Since last time:** with one bullet per mistake above that this round could show, starting with "
               "Fixed or Repeated, and the moment or line that shows it.")
    return "\n\n".join(out)


def retakes_of(d):
    """Rounds that retook this one, oldest first, as (folder, summary)."""
    out = []
    for other in sorted(SESSIONS.iterdir()) if SESSIONS.exists() else []:
        if other != d and other.is_dir() and meta(other).get("retake_of") == d.name:
            out.append(other)
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "answer":
        rd = round_dir(sys.argv[2])
        if not rd:
            sys.exit(f"no round named {sys.argv[2]} in {SESSIONS}")
        sys.path.insert(0, str(ROOM))
        from server import run_capped as _runner  # noqa: E402  the same sandbox the room uses
        configure(_runner)
        a = write_answer(rd)
        print(f"Wrote {answer_file(rd)}: {a['title']}, {len(a['requirements'])} requirements, "
              f"{len(a['fixes'])} fixes, verified={a['verified']}")
    else:
        sys.exit("usage: review.py answer <round folder name>")

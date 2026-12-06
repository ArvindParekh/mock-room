#!/usr/bin/env python3
"""The interview protocol as something to practice, not just know (map/notes/dsa-protocol.md).

Mock rounds lose most on verification, and the protocol's first move is the one
that fixes it: name the edge cases before coding, from the input's type, and write them down, because tests written
after the code check what was written, not what the problem needs. Knowing the list isn't the same as producing it
in thirty seconds under pressure, so this makes it a drill with an objective answer:

  an edge hunt   a problem the user doesn't solve. The user writes only the tests: the asserts they'd run on any solution. They run
                 against the correct solution (every one must pass: an expectation that's wrong is a wrong test) and
                 against several almost-right solutions, each of which passes the given example and breaks on one
                 kind of edge (an empty list, one element, duplicates, a limit of 0...). What their tests catch is the
                 score; what they miss is named, by kind.

Across hunts, every kind the user faced is counted, so the page can say which ones the user forgets ("one element: caught 1 of
4"). That's their edge list's blind spots, from evidence instead of a feeling. The Mock Room's protocol drills
(Opening, Testing) use the same files: an Opening is graded on whether the user asked about those kinds, and a Testing
drill puts one of the almost-right solutions in their editor to find.

A hunt file is protocol/edges/<id>.py (format in protocol/README.md). State is data/protocol.jsonl, one line per
hunt: {at, kind: "hunt", id, seconds, tests, wrong, caught, missed}.

Usage: protocol.py                      today's hunts and their blind spots
       protocol.py check FILE [...]     verify hunt files (for writing new ones)
"""
import argparse
import ast
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDGES = Path(os.environ.get("PROTOCOL_EDGES") or ROOT / "protocol" / "edges")
HARNESS = ROOT / "protocol" / "harness.py"
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))
STATE = Path(os.environ.get("PROTOCOL_STATE") or (Path(tempfile.gettempdir()) / f"protocol-test-{os.getpid()}.jsonl"
                                                  if _TEST else ROOT / "data" / "protocol.jsonl"))
LOCK = threading.Lock()

NEW_PER_DAY = 2     # new hunts a day: each is three minutes, a warm-up beside the reps, not a session of its own
AGAIN_AFTER = 2     # a hunt that missed something comes back this many days later, until it's clean
BLIND_RATE = 0.6    # a kind the user catches less often than this, faced at least twice, is a blind spot
REF, MUT = "# --- reference ---", "# --- mutants ---"

# The kinds of edge, in words they'd say to an interviewer. A hunt file tags each almost-right solution and each test
# with one of these, so what the user misses adds up across problems.
KINDS = {
    "empty": "empty input", "single": "one element", "two": "two elements", "duplicates": "repeated values",
    "all-same": "every value the same", "sorted": "already sorted", "reversed": "sorted backwards",
    "negatives": "negative numbers", "zeros": "zeros", "zero-target": "a target, limit or k of 0",
    "k-bounds": "k of 1 or the whole length", "no-answer": "no valid answer", "whole": "the answer is the whole input",
    "at-ends": "the answer at the very start or end", "ties": "a tie for the answer", "spaces": "spaces or punctuation",
    "case": "upper and lower case", "single-char": "a one-character string", "touching": "ranges that touch at an end",
    "nested": "one range inside another", "unsorted": "input not in order", "one-row": "one row or one column",
    "disconnected": "parts that don't connect", "large": "a large value or count", "boundary": "exactly at the limit",
    "reuse": "using one element twice", "shape": "an irregular shape",
}


class HuntError(ValueError):
    pass


# ---------- the files ----------

FIELD = re.compile(r"^(id|order|minutes|problem|kinds|example|prompt):\s*(.*)$")


def notes(doc):
    lines = (doc or "").strip("\n").splitlines()
    if not lines:
        raise HuntError("no docstring")
    out, key = {"title": lines[0].strip()}, None
    for line in lines[1:]:
        m = FIELD.match(line.rstrip())
        if m and key != "prompt":
            key = m.group(1)
            out[key] = [m.group(2)] if key == "prompt" else m.group(2).strip()
        elif key == "prompt":
            out[key].append(line.rstrip())
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    if "prompt" in out:
        import textwrap
        out["prompt"] = textwrap.dedent("\n".join(out["prompt"])).strip("\n")
    return out


def _defs(src):
    return [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]


def load(path):
    """A hunt as data: {id, title, minutes, order, problem, kinds, example, prompt, name, signature, imports,
    reference, mutants: [{id, kind, label, why, src}], suite: [{src, kind}]}."""
    src = path.read_text()
    if REF not in src or MUT not in src:
        raise HuntError(f"{path.name}: needs {REF!r} and {MUT!r} sections")
    head, rest = src.split(REF, 1)
    ref_src, rest = rest.split(MUT, 1)
    mut_src, _, main = rest.partition('if __name__ == "__main__":')
    n = notes(ast.get_docstring(ast.parse(head), clean=False))
    rid = n.get("id") or path.stem
    if rid != path.stem:
        raise HuntError(f"{path.name}: id {rid!r} doesn't match the file name")
    imports = "\n".join(ast.get_source_segment(head, x) for x in ast.parse(head).body
                        if isinstance(x, (ast.Import, ast.ImportFrom)))
    refs = _defs(ref_src)
    if not refs:
        raise HuntError(f"{path.name}: the reference section defines nothing")
    name = refs[0].name
    sig_line = ref_src.splitlines()[refs[0].lineno - 1].strip()
    kinds = [k.strip() for k in (n.get("kinds") or "").split(",") if k.strip()]
    bad = [k for k in kinds if k not in KINDS]
    if bad:
        raise HuntError(f"{path.name}: unknown kinds {bad} (protocol.py KINDS lists them)")
    mutants = []
    # A def whose name starts with _ is a helper the almost-right versions share (the correct loop they fall back on).
    helpers = "\n\n".join(ast.get_source_segment(mut_src, d) for d in _defs(mut_src) if d.name.startswith("_"))
    for d in _defs(mut_src):
        if d.name.startswith("_"):
            continue
        doc = ast.get_docstring(d) or ""
        m = re.match(r"^([a-z-]+):\s*(.*)$", doc.strip(), re.S)
        if not m or m.group(1) not in KINDS:
            raise HuntError(f"{path.name}: mutant {d.name} needs a docstring starting '<kind>: what goes wrong'")
        mutants.append({"id": d.name, "kind": m.group(1), "label": KINDS[m.group(1)], "why": " ".join(m.group(2).split()),
                        "src": imports + "\n\n" + helpers + "\n\n" + ast.get_source_segment(mut_src, d) + f"\n\n{name} = {d.name}\n"})
    main_lines = main.splitlines()
    suite = []
    for x in ast.parse("if True:" + main).body[0].body if main.strip() else []:
        line = main_lines[x.lineno - 1] if x.lineno - 1 < len(main_lines) else ""
        text = "\n".join(main_lines[x.lineno - 1:x.end_lineno]).strip()
        kind = (re.search(r"#\s*([a-z-]+)\s*$", line) or [None, None])[1]
        suite.append({"src": text, "kind": kind if kind in KINDS else None})
    try:
        minutes = float(n.get("minutes") or 3)
        order = int(n.get("order") or 0)
    except ValueError as e:
        raise HuntError(f"{path.name}: {e}")
    if not n.get("example") or not n.get("prompt"):
        raise HuntError(f"{path.name}: needs example: and prompt: fields")
    return {"id": rid, "title": n["title"], "minutes": minutes, "order": order, "problem": n.get("problem") or "",
            "kinds": kinds, "example": n["example"], "prompt": n["prompt"], "name": name, "signature": sig_line,
            "imports": imports, "reference": imports + "\n\n" + ref_src.strip() + "\n", "mutants": mutants,
            "suite": suite}


_cache = {"key": None, "data": None}
def catalog():
    """{"hunts": [hunt, ...] by order, "by_id": {...}, "broken": [(file, why)]}, reloaded when a file changes."""
    files = sorted(EDGES.glob("*.py")) if EDGES.is_dir() else []

    def mtime(p):
        try:
            return p.stat().st_mtime
        except OSError:
            return None

    key = tuple((str(p), mtime(p)) for p in files)
    if _cache["key"] == key:
        return _cache["data"]
    hunts, broken = [], []
    for p in files:
        try:
            hunts.append(load(p))
        except (HuntError, SyntaxError, OSError, ValueError) as e:
            broken.append((p.name, str(e)))
    hunts.sort(key=lambda h: (h["order"], h["id"]))
    data = {"hunts": hunts, "by_id": {h["id"]: h for h in hunts}, "broken": broken}
    _cache.update(key=key, data=data)
    return data


def starter(h):
    """Their editor to begin with: the example as the first test, and room for the rest."""
    return ("# Tests only: one assert per input that could break a solution.\n\n"
            f"assert {h['example']}\n")


# ---------- running tests ----------

def run_plain(cmd, cwd, timeout):
    """subprocess, for the CLI; the server passes its own capped runner instead."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        return "", "", None


def run_tests(impl, tests, name, runner=run_plain):
    """One harness run: the tests against one implementation."""
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "impl.py").write_text(impl)
        (Path(t) / "tests.py").write_text(tests)
        _, err, code = runner([sys.executable, "-I", str(HARNESS), "impl.py", "tests.py", name, "out.json"], t, 60)
        try:
            return json.loads((Path(t) / "out.json").read_text())
        except (OSError, ValueError):
            return {"load_error": "the check didn't finish" if code is None else (err or "the harness failed")[-300:],
                    "tests": []}


def run_all(h, tests, runner=run_plain):
    """The tests against the reference and every almost-right version, in parallel (each is its own process)."""
    jobs = [("reference", h["reference"])] + [(m["id"], m["src"]) for m in h["mutants"]]
    out = {}

    def one(key, impl):
        out[key] = run_tests(impl, tests, h["name"], runner)

    threads = [threading.Thread(target=one, args=j) for j in jobs]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return out


def grade(h, code, runner=run_plain):
    """Their tests, graded: which are wrong (fail on the correct solution), and which almost-right versions they catch.
    A wrong test catches nothing: it would fail on a correct solution too."""
    res = run_all(h, code, runner)
    ref = res["reference"]
    if ref["load_error"]:
        return {"error": ref["load_error"]}
    tests = [t for t in ref["tests"] if not t.get("setup")]
    if not tests:
        return {"error": "No asserts yet."}
    wrong = [{"line": t["line"], "src": t["src"], "got": t.get("got"), "detail": t.get("detail")}
             for t in ref["tests"] if t["status"] != "passed"]
    good = {t["line"] for t in tests if t["status"] == "passed"}
    mutants = []
    for m in h["mutants"]:
        r = res[m["id"]]
        by = [t["line"] for t in r["tests"] if t["line"] in good and t["status"] != "passed"]
        mutants.append({"id": m["id"], "kind": m["kind"], "label": m["label"], "why": m["why"], "caught": bool(by),
                        "by": by})
    return {"tests": len(tests), "wrong": wrong, "mutants": mutants,
            "caught": sum(m["caught"] for m in mutants), "total": len(mutants),
            "model": [{"src": s["src"], "kind": s["kind"], "label": KINDS.get(s["kind"] or "", "")} for s in h["suite"]]}


def verify(path, runner=run_plain):
    """A new hunt file, checked the way protocol/README.md asks: (ok, problems)."""
    try:
        h = load(path)
    except (HuntError, SyntaxError) as e:
        return False, [str(e)]
    probs = []
    suite = "\n".join(s["src"] for s in h["suite"])
    res = run_all(h, suite, runner)
    ref = res["reference"]
    if ref["load_error"]:
        return False, [f"reference: {ref['load_error']}"]
    for t in ref["tests"]:
        if t["status"] != "passed":
            probs.append(f"reference fails its own test: {t['src']} (got {t.get('got')}, {t.get('detail')})")
    kind_of = {x["src"]: x["kind"] for x in h["suite"]}
    tagged = collections.Counter(s["kind"] for s in h["suite"] if s["kind"])
    for k in h["kinds"]:
        if not tagged[k]:
            probs.append(f"no test in the suite is tagged # {k}")
    for s in h["suite"]:
        if not s["kind"]:
            probs.append(f"suite test without a kind tag: {s['src'][:80]}")
    if len(h["mutants"]) < 4:
        probs.append(f"{len(h['mutants'])} mutants: at least 4")
    example = f"assert {h['example']}"
    for m in h["mutants"]:
        if m["kind"] not in h["kinds"]:
            probs.append(f"mutant {m['id']}: kind {m['kind']} isn't in kinds:")
        ex = run_tests(m["src"], example, h["name"], runner)
        if ex["load_error"] or any(t["status"] != "passed" for t in ex["tests"]):
            probs.append(f"mutant {m['id']} fails the example, so the example alone would catch it")
        r = res[m["id"]]
        failed = [t for t in r["tests"] if t["status"] != "passed"]
        if r["load_error"] or not failed:
            probs.append(f"mutant {m['id']}: {r['load_error'] or 'passes every suite test (nothing catches it)'}")
        # It must break on its own kind of edge: that's what a miss will be reported as.
        if failed and not any(kind_of.get(t["src"]) == m["kind"] for t in failed):
            probs.append(f"mutant {m['id']} ({m['kind']}) fails only tests of other kinds")
    ex = run_tests(h["reference"], example, h["name"], runner)
    if any(t["status"] != "passed" for t in ex["tests"]):
        probs.append("the reference fails the example")
    return not probs, probs


# ---------- their record ----------

def events():
    try:
        lines = STATE.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(e, dict) and e.get("id"):
            out.append(e)
    return out


def record(hid, result, seconds):
    ev = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "kind": "hunt", "id": hid,
          "seconds": int(seconds or 0), "tests": result["tests"], "wrong": len(result["wrong"]),
          "caught": [m["id"] for m in result["mutants"] if m["caught"]],
          "missed": [m["id"] for m in result["mutants"] if not m["caught"]]}
    with LOCK:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        with STATE.open("a") as f:
            f.write(json.dumps(ev) + "\n")
    return ev


def local_date(stamp):
    try:
        return dt.datetime.fromisoformat(stamp).date()
    except (TypeError, ValueError):
        return dt.date.min


def kinds_record(evs, cat):
    """kind -> {faced, caught, label}: over every hunt's first try of the day, each almost-right version the user faced."""
    out = collections.defaultdict(lambda: {"faced": 0, "caught": 0})
    seen = set()
    for e in evs:
        h = cat["by_id"].get(e["id"])
        key = (e["id"], local_date(e.get("at")))
        if not h or key in seen:
            continue
        seen.add(key)
        kind_of = {m["id"]: m["kind"] for m in h["mutants"]}
        for mid in e.get("caught") or []:
            if mid in kind_of:
                out[kind_of[mid]]["faced"] += 1
                out[kind_of[mid]]["caught"] += 1
        for mid in e.get("missed") or []:
            if mid in kind_of:
                out[kind_of[mid]]["faced"] += 1
    return {k: {**v, "label": KINDS[k], "rate": v["caught"] / v["faced"] if v["faced"] else None} for k, v in out.items()}


def state(day=None, evs=None):
    """Everything the Protocol page shows: today's hunts (new ones, then any that missed something and are due
    again), every hunt with its last result, and the kinds the user catches and misses."""
    day = day or dt.date.today()
    cat = catalog()
    evs = events() if evs is None else evs
    by = collections.defaultdict(list)
    for e in sorted(evs, key=lambda e: e.get("at") or ""):
        by[e["id"]].append(e)
    rows, new, again, done_today = [], [], [], []
    for h in cat["hunts"]:
        es = by.get(h["id"], [])
        last = es[-1] if es else None
        today_es = [e for e in es if local_date(e.get("at")) == day]
        row = {"id": h["id"], "title": h["title"], "minutes": h["minutes"], "kinds": [KINDS[k] for k in h["kinds"]],
               "tries": len(es), "last": None}
        if last:
            row["last"] = {"date": local_date(last["at"]).isoformat(), "caught": len(last.get("caught") or []),
                           "total": len(last.get("caught") or []) + len(last.get("missed") or []), "wrong": last.get("wrong", 0)}
        rows.append(row)
        if today_es:
            done_today.append({**row, "today": {"caught": len(today_es[0].get("caught") or []),
                                                "total": len(today_es[0].get("caught") or []) + len(today_es[0].get("missed") or [])}})
        elif not es:
            new.append(row)
        elif (last.get("missed") or last.get("wrong")) and (day - local_date(last["at"])).days >= AGAIN_AFTER:
            again.append({**row, "again": True})
    # New ones done today count against today's room for new ones; a hunt done again doesn't.
    room = max(0, NEW_PER_DAY - sum(1 for d in done_today if local_date(by[d["id"]][0].get("at")) == day))
    today = again + new[:room]
    kinds = kinds_record(evs, cat)
    blind = sorted((dict(kind=k, **v) for k, v in kinds.items() if v["faced"] >= 2 and v["rate"] < BLIND_RATE),
                   key=lambda x: (x["rate"], -x["faced"]))
    return {"date": day.isoformat(), "today": today, "done": done_today, "hunts": rows,
            "kinds": [dict(kind=k, **v) for k, v in sorted(kinds.items(), key=lambda kv: (kv[1]["rate"] if kv[1]["rate"] is not None else 2, kv[0]))],
            "blind": blind, "broken": cat["broken"], "total": len(cat["hunts"]),
            "minutes": round(sum(h["minutes"] for h in today))}


def card(hid):
    h = catalog()["by_id"].get(hid)
    if not h:
        raise HuntError("no such hunt")
    return {"id": h["id"], "title": h["title"], "minutes": h["minutes"], "prompt": h["prompt"], "name": h["name"],
            "signature": h["signature"], "starter": starter(h), "example": h["example"], "mutants": len(h["mutants"])}


def check(hid, code, seconds, runner=run_plain, save=True):
    h = catalog()["by_id"].get(hid)
    if not h:
        raise HuntError("no such hunt")
    code = str(code or "")[:20000]
    result = grade(h, code, runner)
    if "error" in result:
        return result
    if save:
        record(hid, result, seconds)
    return {**result, "state": state()}


# ---------- the room's drills (Opening, Testing) ----------

def editor_code(h, m):
    """An almost-right solution as their editor shows it in a Testing drill: under the task's own name and signature,
    without the docstring that names its bug. None when it leans on a shared helper (that would be the right answer
    sitting next to it)."""
    tree = ast.parse(m["src"])
    helpers = {d.name for d in tree.body if isinstance(d, ast.FunctionDef) and d.name.startswith("_")}
    fn = next(d for d in tree.body if isinstance(d, ast.FunctionDef) and d.name == m["id"])
    if any(isinstance(n, ast.Name) and n.id in helpers for n in ast.walk(fn)):
        return None
    ref = next(d for d in ast.parse(h["reference"]).body if isinstance(d, ast.FunctionDef))
    if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(getattr(fn.body[0], "value", None), ast.Constant):
        fn.body = fn.body[1:] or [ast.Pass()]
    fn.name, fn.args, fn.returns = ref.name, ref.args, ref.returns
    for n in ast.walk(fn):  # a recursive almost-right version calls itself by its own name
        if isinstance(n, ast.Name) and n.id == m["id"]:
            n.id = ref.name
    body = ast.unparse(fn)
    used = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)} | {n.value.id for n in ast.walk(fn)
                                                                       if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    # Only the imports it uses: an unused one is a hint about the right solution.
    keep = [line for line in h["imports"].splitlines()
            if any(re.search(rf"\b{re.escape(u)}\b", line.split("import", 1)[1]) for u in used)]
    return ("\n".join(keep) + "\n\n\n" if keep else "") + body + "\n"


def pick_case(drill, recent=(), evs=None):
    """The problem (and for a Testing drill, the almost-right solution) a drill uses: {hunt, mutant}. An Opening
    takes a problem the user hasn't hunted yet when there is one (its edges are what the user should ask about, unseen); a
    Testing drill takes a solution whose kind of bug is one of their blind spots when the user has any. `recent`: hunt ids
    the last drills used, kept for last."""
    import random
    cat = catalog()
    if not cat["hunts"]:
        return None
    evs = events() if evs is None else evs
    hunted = {e["id"] for e in evs}
    rank = lambda h: (h["id"] in recent, h["id"] in hunted if drill == "opening" else False, random.random())  # noqa: E731
    if drill == "testing":
        blind = {b["kind"] for b in state(evs=evs)["blind"]}
        options = [(h, m) for h in cat["hunts"] for m in h["mutants"] if editor_code(h, m)]
        if not options:
            return None
        options.sort(key=lambda hm: (hm[1]["kind"] not in blind, *rank(hm[0])))
        h, m = options[0]
        return {"hunt": h["id"], "mutant": m["id"]}
    return {"hunt": sorted(cat["hunts"], key=rank)[0]["id"], "mutant": None}


def case_brief(case):
    """What the interviewer is told about a drill's problem: the problem as written, the kinds of edge the input
    calls for, and for a Testing drill the bug that's in their editor. Private: the interviewer never reads it out."""
    h = catalog()["by_id"].get(case["hunt"])
    if not h:
        return None
    out = {"hunt": h["id"], "title": h["title"], "prompt": h["prompt"], "signature": h["signature"], "name": h["name"],
           "example": h["example"], "kinds": [KINDS[k] for k in h["kinds"]], "suite": [x["src"] for x in h["suite"]]}
    m = next((m for m in h["mutants"] if m["id"] == case.get("mutant")), None)
    if m:
        out.update(code=editor_code(h, m), bug={"kind": KINDS[m["kind"]], "why": m["why"]})
    return out


def final_check(case, code, runner=run_plain):
    """A Testing drill's objective check: their final code against the hunt's full list. {passed, total, failing}."""
    h = catalog()["by_id"].get(case["hunt"])
    if not h or not (code or "").strip():
        return None
    r = run_tests(code, "\n".join(x["src"] for x in h["suite"]), h["name"], runner)
    if r["load_error"]:
        return {"passed": 0, "total": len(h["suite"]), "failing": [r["load_error"]]}
    fails = [t["src"] for t in r["tests"] if t["status"] != "passed"]
    return {"passed": len(r["tests"]) - len(fails), "total": len(r["tests"]), "failing": fails[:6]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("files", nargs="+")
    a = ap.parse_args()
    if a.cmd == "check":
        bad = 0
        for f in a.files:
            ok, probs = verify(Path(f).resolve())
            print(("OK   " if ok else "FAIL ") + f)
            for p in probs:
                print("     " + p)
            bad += not ok
        sys.exit(1 if bad else 0)
    s = state()
    print(f"Edge hunts today ({s['minutes']} min):" if s["today"] else "No edge hunts due today.")
    for h in s["today"]:
        print(f"  {h['title']}{' (again: it missed something last time)' if h.get('again') else ''}")
    if s["blind"]:
        print("Blind spots: " + "; ".join(f"{b['label']} (caught {b['caught']} of {b['faced']})" for b in s["blind"]))
    for f, why in s["broken"]:
        print(f"  broken: {f}: {why}")


if __name__ == "__main__":
    main()

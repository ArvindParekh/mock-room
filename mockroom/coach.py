"""The coach: after a round is scored, what their practice changes because of it.

A scorecard says what went wrong ("`for i in range(nums)` raises a TypeError", "the grow-then-shrink loop never
ran"), and until now that stayed on the page: their reps and their problems came only from their practice log and Pair's
journal, which never see a mock round. So once a round is scored, the coach turns the scorecard into a lesson
(scripts/lessons.py holds it; reps.py and loop.py act on it):
  - the round's own problem comes back the next day, to redo from a blank editor in the room's practice page, unless
    the round cleared the bar (a rule, not a judgment: the same rule the loop uses for problems that beat them);
  - for a Python round, one Claude reading picks the reps that train exactly what went wrong, any mechanic no rep
    drills (a gap), and bank problems that bend the same idea;
  - for each gap, the coach writes a new Python rep and keeps it only if reps/check.py passes it: its reference
    passes its tests, an empty body doesn't, and every planted mistake is caught. A rep that fails twice is dropped.
The round's report shows the lesson, and the user can take any part of it out.
"""
import datetime as dt
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

import review

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
PROMPTS = ROOM / "prompts"
MODEL = os.environ.get("MOCKROOM_COACH_MODEL", "opus")
MAX_REPS, MAX_GAPS, MAX_NEXT = 4, 2, 2
CHECK_TIMEOUT = 300

MODE_WORDS = {"coding": "coding", "lld": "low-level design", "frontend": "front-end", "backend": "back-end"}
VERDICTS = {"strong hire", "hire", "lean hire", "lean no hire", "no hire"}

WRITING = set()   # round folders whose lesson is being worked out now
FAILED = {}       # round folder name -> why the last try failed (in memory: a restart clears it, and the user can retry)
_lock = threading.Lock()
_script = None
_run = None


def configure(script, runner):
    """The server's loader for scripts/*.py (reloaded when they change), so the coach reads the same reps, bank and
    lessons the pages do; and its runner for code, so a rep the coach writes runs the way answer keys do."""
    global _script, _run
    _script, _run = script, runner


class CoachError(Exception):
    pass


# ---------- reading the round ----------

def verdict_of(d):
    v = review.scorecard_summary(review._read(d, "scorecard.md")).get("verdict")
    return v.strip() if isinstance(v, str) and v.strip().lower() in VERDICTS else None


def is_real(d):
    """A real interview, written in by /prep's debrief (scripts/real_round.py): no rubric score, their account instead
    of a transcript, and whether the user solved it."""
    return bool(review.meta(d).get("real"))


def real_solved(d):
    return bool(review.scorecard_summary(review._read(d, "scorecard.md")).get("solved"))


def eligible(d):
    """A scored round (or a debriefed real interview) in a room with an editor, recent enough for a lesson to still
    ask anything (scripts/lessons.py lets one go after LESSON_DAYS): its problem can be redone and checked, and its
    code read."""
    young = (dt.date.today() - round_date(d)).days <= _script("lessons").LESSON_DAYS
    return review.mode_of(d) in review.EDITOR_MODES and young and (verdict_of(d) is not None or is_real(d))


def label_of(d):
    """The round as a phrase in a sentence: "your Acme coding round"."""
    company = (review.meta(d).get("company") or "").strip()
    if is_real(d):
        name = (review.meta(d).get("round_name") or "").strip()
        return f"your real {name}" if name else f"your real {company.capitalize()} interview".replace("  ", " ")
    word = MODE_WORDS.get(review.mode_of(d), review.mode_of(d))
    return f"your {company.capitalize()} {word} round" if company and company != "none" else f"your {word} round"


def round_date(d):
    m = review.NAME.fullmatch(d.name)
    return dt.date.fromisoformat(m.group(1)) if m else dt.date.today()


def round_at(d):
    """When the round started, from its folder name: the lesson's moment (a rep done after it answers it)."""
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-(\d{6}).*", d.name)
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d%H%M%S") if m else dt.datetime.now()


# ---------- the plan ----------

# The protocol's moves (map/notes/dsa-protocol.md) as the coach grades them in a full round, in their order; the room's
# drills grade the same ids (prompts/drill-scoring.md), so the Protocol page can add them up across both.
MOVES = {"restate": "Restated the problem", "size": "Asked the input size", "edges": "Asked about edge cases",
         "edge-list": "Wrote the edge list down", "brute": "Gave a brute force and its cost",
         "better": "Gave a better approach and its cost", "ask": "Asked before coding",
         "expect": "Said the expected output first", "exact": "Compared exactly, not by eye",
         "edges-run": "Ran the edge list", "complexity": "Stated the final complexity"}
STATUSES = ["done", "partial", "prompted", "missed"]

PLAN_SCHEMA_BASE = {
    "type": "object", "additionalProperties": False,
    "required": ["summary", "reps", "gaps", "next"],
    "properties": {
        "summary": {"type": "string"},
        "gaps": {"type": "array", "maxItems": MAX_GAPS, "items": {
            "type": "object", "additionalProperties": False, "required": ["title", "drill", "evidence"],
            "properties": {"title": {"type": "string"}, "drill": {"type": "string"}, "evidence": {"type": "string"}}}},
    },
}


def plan_schema(rep_ids, slugs):
    s = json.loads(json.dumps(PLAN_SCHEMA_BASE))
    s["required"] = s["required"] + ["protocol", "drills"]
    s["properties"]["protocol"] = {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "status", "at", "note"],
        "properties": {"id": {"type": "string", "enum": list(MOVES)}, "status": {"type": "string", "enum": STATUSES},
                       "at": {"type": ["string", "null"]}, "note": {"type": "string"}}}}
    s["properties"]["drills"] = {"type": "array", "maxItems": 2, "items": {
        "type": "object", "additionalProperties": False, "required": ["kind", "why"],
        "properties": {"kind": {"type": "string", "enum": ["opening", "testing"]}, "why": {"type": "string"}}}}
    item = lambda key, values: {"type": "object", "additionalProperties": False, "required": [key, "why"],
                                "properties": {key: {"type": "string", "enum": values}, "why": {"type": "string"}}}
    s["properties"]["reps"] = {"type": "array", "maxItems": MAX_REPS, "items": item("id", rep_ids)}
    s["properties"]["next"] = {"type": "array", "maxItems": MAX_NEXT, "items": item("slug", slugs)}
    return s


def rep_lines(reps):
    """Every rep the coach may pick, with how the user's doing on it and what it drills (its first listed mistake)."""
    built = reps.build()
    levels = {x["id"]: x["level"] for deck in built["decks"].values() for x in deck["reps"]}
    out = []
    for r in reps.catalog()["reps"]:
        drills = " ".join((r["mistakes"] or [r["shape"] or r["why"] or ""])[0].split())[:130]
        core = ", core" if reps.is_core(r) else ""
        out.append(f"{r['id']} | {r['deck']}{core} | {r['title']} | {', '.join(r['patterns']) or '-'} | "
                   f"{levels.get(r['id'], 'new')} | {drills}")
    return out


def bank_lines(practice):
    """Every bank problem, with whether the user has solved it before (the coach should send them somewhere new)."""
    t = practice.today_mod()
    solved, tried = set(), set()
    for a in t.attempts(t.load_log()):
        (tried if t.tripped(a) or a.get("result") in ("seen", "recall") else solved).add(a.get("slug"))
    out = []
    for p in practice.catalog()["problems"]:
        log = practice.log_slug(p)
        mark = "solved before" if log in solved else "tried" if log in tried else "new"
        out.append(f"{p['slug']} | {p['title']} | {p['pattern']} | {p['difficulty']} | {mark}")
    return out


def ask_coach(d):
    reps, practice = _script("reps"), _script("practice")
    cat = reps.catalog()
    bank = practice.catalog()["problems"]
    summary = review.scorecard_summary(review._read(d, "scorecard.md"))
    code = review.final_code(d) or "(no code saved)"
    if is_real(d):
        # A real interview: no rubric, no timed transcript. The debrief is their account of it, which is what there is.
        head = [f"## The round\n{label_of(d)}, {round_date(d):%b %d}. A real interview, not a mock: there is no "
                f"scorecard and no transcript, only the problem, their final code and their debrief. "
                f"Solved: {'yes' if real_solved(d) else 'no'}. Topic: {summary.get('topic') or '-'}.",
                "## The problem, as it was given\n" + review.parts_md(review.pad_parts(d)),
                "## Their debrief\n" + review._read(d, "scorecard.md")]
    else:
        head = [f"## The round\n{label_of(d)}, {round_date(d):%b %d}. Verdict: {verdict_of(d)}. "
                f"Scores: {json.dumps(summary.get('scores') or {})}. Topic: {summary.get('topic') or '-'}.",
                "## Its scorecard\n" + review._read(d, "scorecard.md"),
                # The transcript, for when each move of the protocol happened (the scorecard quotes only some moments).
                "## Its transcript\n" + review._read(d, "transcript.md")[:45000]]
    payload = "\n\n".join(head + [
        f"## Their final code\n```python\n{code[:8000]}\n```",
        "## Reps (id | deck | title | patterns | their level | what it drills)\n" + "\n".join(rep_lines(reps)),
        "## Bank problems (slug | title | pattern | difficulty | their history)\n" + "\n".join(bank_lines(practice)),
    ])
    r = review.run_json((PROMPTS / "coach.md").read_text(), payload,
                        plan_schema([x["id"] for x in cat["reps"]], [p["slug"] for p in bank]), MODEL)
    known_reps, known_slugs = {x["id"] for x in cat["reps"]}, {p["slug"] for p in bank}

    def picks(key, known, limit):
        out, seen = [], set()
        for x in r.get(key) or []:
            k = x.get("id" if key == "reps" else "slug") if isinstance(x, dict) else None
            if k in known and k not in seen:
                seen.add(k)
                out.append({("id" if key == "reps" else "slug"): k, "why": review._str(x.get("why"), 300)})
        return out[:limit]

    gaps = [{k: review._str(g.get(k), 400) for k in ("title", "drill", "evidence")}
            for g in r.get("gaps") or [] if isinstance(g, dict) and g.get("drill")][:MAX_GAPS]
    protocol, seen = [], set()
    for m in r.get("protocol") or []:
        if isinstance(m, dict) and m.get("id") in MOVES and m["id"] not in seen and m.get("status") in STATUSES:
            seen.add(m["id"])
            at = m.get("at") if isinstance(m.get("at"), str) and re.fullmatch(r"\d{1,2}:\d{2}", m.get("at") or "") else None
            protocol.append({"id": m["id"], "label": MOVES[m["id"]], "status": m["status"], "at": at,
                             "note": review._str(m.get("note"), 300)})
    protocol.sort(key=lambda m: list(MOVES).index(m["id"]))
    drills = [{"kind": x["kind"], "why": review._str(x.get("why"), 300)} for x in r.get("drills") or []
              if isinstance(x, dict) and x.get("kind") in ("opening", "testing")][:2]
    if is_real(d):
        protocol = []  # their account has no clock: the Protocol page's counts come only from timed records
    return {"summary": review._str(r.get("summary"), 500), "reps": picks("reps", known_reps, MAX_REPS),
            "gaps": gaps, "next": picks("next", known_slugs, MAX_NEXT), "protocol": protocol,
            "drills": list({x["kind"]: x for x in drills}.values())}


# ---------- writing a rep for a gap ----------

AUTHOR_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["id", "file", "mutants"],
    "properties": {
        "id": {"type": "string", "pattern": "^py-[a-z0-9]+(-[a-z0-9]+)*$"},
        "file": {"type": "string"},
        "mutants": {"type": "array", "minItems": 2, "maxItems": 3, "items": {"type": "string"}},
    },
}


def stamp_file(text, rid, order, round_name):
    """The file as the deck keeps it: its id and order set by the room, and the round it was written for."""
    lines = text.replace("\r\n", "\n").split("\n")
    lines = [l for l in lines if not re.match(r"^(id|order|written for):", l)]
    blank = next((i for i, l in enumerate(lines) if i > 0 and not l.strip()), None)  # the line after the title
    if blank is None:
        lines[1:1] = [""]
        blank = 1
    lines[blank + 1:blank + 1] = [f"id: {rid}", f"order: {order}", f"written for: {round_name}"]
    return "\n".join(lines)


def check_rep(text, mutants, rid):
    """reps/check.py on a candidate: (passed, the check's report). It runs in a scratch folder, through the room's
    runner (output capped, a time limit, everything it started killed after), the same treatment the answer keys'
    model-written Python gets; like that, it runs as them, without network or filesystem isolation. Nothing reaches
    the deck unless it passes."""
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / f"{rid}.py"
        f.write_text(text)
        ms = []
        for i, m in enumerate(mutants, 1):
            (Path(t) / f"mutant{i}.py").write_text(m)
            ms.append(str(Path(t) / f"mutant{i}.py"))
        out, err, code = _run([sys.executable, str(PREP / "reps" / "check.py"), str(f), *ms], t, CHECK_TIMEOUT)
        if code is None:
            return False, "the check timed out: a test loops forever"
        return code == 0, (out + err)[-3000:]


def author(d, gap):
    """A new Python rep for one gap, in the deck if it passes the check; None if two tries didn't."""
    reps = _script("reps")
    if os.environ.get("MOCKROOM_CLAUDE") and not os.environ.get("REPS_DIR"):
        return None  # under the tests' stand-in Claude, only ever into a copy of the decks, never their real one
    deck_dir = reps.DECKS["python"]
    cat = reps.catalog()
    mine = [r for r in cat["reps"] if r["deck"] == "python"]
    order = max((r["order"] for r in mine), default=0) + 10
    examples = "\n\n".join(f"### {p.name}\n```python\n{p.read_text()}\n```"
                           for p in (deck_dir / "py-swap.py", deck_dir / "py-range.py") if p.exists())
    base = "\n\n".join([
        "## The file format\n" + (PREP / "reps" / "README.md").read_text(),
        "## Two reps in the deck, as examples\n" + examples,
        "## Reps already in the Python deck (don't duplicate one)\n"
        + "\n".join(f"{r['id']}: {r['title']}" for r in mine),
        f"## The round\n{label_of(d)}, {round_date(d):%b %d}",
        f"## The gap\nTitle: {gap['title']}\nWhat to drill: {gap['drill']}\nWhat happened in the round: {gap['evidence']}",
    ])
    feedback = ""
    for _ in range(2):
        r = review.run_json((PROMPTS / "rep-author.md").read_text(), base + feedback, AUTHOR_SCHEMA, MODEL)
        rid = str(r.get("id") or "")
        if not re.fullmatch(r"py-[a-z0-9]+(-[a-z0-9]+)*", rid) or rid in cat["by_id"] or (deck_dir / f"{rid}.py").exists():
            feedback = f"\n\n## Your last attempt\nIts id {rid!r} is taken or malformed. Pick a new py- id."
            continue
        text = stamp_file(str(r.get("file") or ""), rid, order, d.name)
        ok, report = check_rep(text, [str(m) for m in r.get("mutants") or []], rid)
        if ok:
            with _lock:
                if (deck_dir / f"{rid}.py").exists():
                    return None
                (deck_dir / f"{rid}.py").write_text(text)
            title = (text.split("\n", 1)[0].lstrip('r"').strip() or rid)
            return {"id": rid, "title": title, "why": gap["evidence"] or gap["drill"]}
        feedback = f"\n\n## Your last attempt failed the check\n```\n{report}\n```\nFix exactly that."
    print(f"coach: {d.name}: no rep for {gap['title']!r} passed the check", file=sys.stderr)
    return None


# ---------- the lesson ----------

def plan(d):
    """Work out and save one round's lesson. Raises CoachError when the round can't have one."""
    if not eligible(d):
        raise CoachError("only a scored round with an editor gets a lesson")
    lessons = _script("lessons")
    verdict = verdict_of(d)
    summary = review.scorecard_summary(review._read(d, "scorecard.md"))
    again = None
    if is_real(d):
        verdict = None  # a real interview has no rubric verdict; whether the user solved it decides the redo
        if not real_solved(d) and review.pad_parts(d):
            again = {"how": "not solved in the interview"}
    elif lessons.needs_again(verdict, bool(review.pad_parts(d))):
        again = {"how": f"{verdict.lower()} in the round"}
    picks = {"summary": "", "reps": [], "gaps": [], "next": [], "protocol": [], "drills": []}
    new_reps = []
    if review.lang_of(d) == "python":
        picks = ask_coach(d)
        for g in picks["gaps"]:
            try:
                r = author(d, g)
            except review.ReviewError as e:  # one rep not written is no reason to lose the rest of the lesson
                print(f"coach: {d.name}: writing a rep: {e}", file=sys.stderr)
                r = None
            if r:
                new_reps.append(r)
    said = picks["summary"] or (
        "This round's problem comes back tomorrow, to redo from a blank editor." if again
        else "Nothing to change: the round cleared the bar.")
    lesson = {"kind": "lesson", "at": round_at(d).isoformat(timespec="seconds"),
              "written": dt.datetime.now().isoformat(timespec="seconds"), "round": d.name, "label": label_of(d),
              "mode": review.mode_of(d), "verdict": verdict, "real": is_real(d), "topic": summary.get("topic") if isinstance(summary.get("topic"), str) else "",
              "summary": said, "reps": picks["reps"], "new_reps": new_reps, "again": again, "next": picks["next"],
              "gaps": [g["title"] for g in picks["gaps"]], "protocol": picks["protocol"], "drills": picks["drills"]}
    lessons.append(lesson)
    return lesson


def claim(d):
    """Mark a round's lesson as being written; False if it already is. The server claims it before the round stops
    saying "scoring", so the page never sees a scored round with no lesson coming."""
    with _lock:
        if d in WRITING:
            return False
        WRITING.add(d)
        return True


def plan_now(d, claimed=False):
    """plan(), recorded for the page: WRITING while it runs, FAILED with the reason if it doesn't finish."""
    if not claimed and not claim(d):
        return
    try:
        FAILED.pop(d.name, None)
        plan(d)
    except Exception as e:  # whatever it was, the page must hear it failed, not that no lesson was ever tried
        FAILED[d.name] = str(e) if isinstance(e, (CoachError, review.ReviewError)) else f"{type(e).__name__}: {e}"
        print(f"coach: {d.name}: {e}", file=sys.stderr)
    finally:
        WRITING.discard(d)


def start(d):
    """Work a lesson out in the background. Claimed here, before the thread starts, so the answer to the request
    that started it already says "writing"."""
    if claim(d):
        threading.Thread(target=plan_now, args=(d, True), daemon=True).start()


# ---------- for the page ----------

def view(l):
    """A lesson as the report shows it: each part with its title, link and whether it still stands."""
    reps, practice, lessons = _script("reps"), _script("practice"), _script("lessons")
    cat = reps.catalog()
    bank = {p["slug"]: p for p in practice.catalog()["problems"]}
    done_ids = {e.get("id") for e in reps.events()} if l["new_reps"] else set()

    def rep_row(x, written):
        r = cat["by_id"].get(x["id"])
        if not r:
            return None
        return {"id": x["id"], "title": r["title"], "deck": r["deck"], "core": reps.is_core(r), "why": x.get("why"),
                "dropped": x["dropped"], "written": written, "href": f"#/rep/{x['id']}",
                # A written rep the user has done is theirs: taking it out drops the pull and keeps the file (change()).
                "done": written and x["id"] in done_ids}

    out = {"round": l["round"], "label": l.get("label"), "verdict": l.get("verdict"), "summary": l.get("summary"),
           "at": l.get("at"), "topic": l.get("topic"),
           "reps": [x for x in (rep_row(x, False) for x in l["reps"]) if x],
           "new_reps": [x for x in (rep_row(x, True) for x in l["new_reps"]) if x],
           "next": [{"slug": x["slug"], "title": bank[x["slug"]]["title"], "difficulty": bank[x["slug"]]["difficulty"],
                     "url": practice.url(bank[x["slug"]]), "why": x.get("why"), "dropped": x["dropped"]}
                    for x in l["next"] if x["slug"] in bank],
           "again": None, "protocol": l.get("protocol") or [],
           "drills": [{**x, "dropped": f"drill:{x['kind']}" in l["drops"]} for x in l.get("drills") or []]}
    if l.get("again"):
        s = lessons.again_state(l, dt.date.today())
        out["again"] = {"how": l["again"].get("how"), "dropped": l["again"]["dropped"], "href": f"#/practice/{l['round']}",
                        "held": s["cleared_at"].isoformat(timespec="minutes") if s["cleared_at"] else None,
                        "due": (round_date_of(l) + dt.timedelta(days=1)).isoformat()}
    return out


def round_date_of(l):
    return l["at_dt"].date()


def state(d):
    """Where a round's lesson stands: writing, ready (with it), failed (with why), or none (and whether it can have
    one: a round scored before the coach existed can be worked out on request). It never raises: a broken lessons
    file must not take the round's report down with it."""
    try:
        return _state(d)
    except Exception as e:
        print(f"coach: {d.name}: {e!r}", file=sys.stderr)
        return {"status": "failed", "error": f"{type(e).__name__}: {e}", "eligible": False}


def _state(d):
    if d in WRITING:
        return {"status": "writing"}
    l = _script("lessons").lessons().get(d.name)
    if l:
        return {"status": "ready", "lesson": view(l)}
    if d.name in FAILED:
        return {"status": "failed", "error": FAILED[d.name], "eligible": eligible(d)}
    return {"status": "none", "eligible": eligible(d)}


def change(d, item, keep=False):
    """Take one part of a lesson out (or put it back). A rep the coach wrote for this round goes from the deck too,
    unless the user has already done it: then it's theirs, and only the pull is dropped."""
    lessons = _script("lessons")
    l = lessons.lessons().get(d.name)
    if not l:
        raise CoachError("this round has no lesson")
    parts = ({"again"} if l.get("again") else set()) | {f"rep:{x['id']}" for x in l["reps"] + l["new_reps"]} \
        | {f"next:{x['slug']}" for x in l["next"]} | {f"drill:{x['kind']}" for x in l.get("drills") or []}
    if item not in parts:
        raise CoachError("that isn't part of this round's lesson")
    lessons.append({"kind": "keep" if keep else "drop", "at": dt.datetime.now().isoformat(timespec="seconds"),
                    "round": d.name, "item": item})
    rid = item[4:] if item.startswith("rep:") else None
    if not keep and rid and any(x["id"] == rid for x in l["new_reps"]):
        reps = _script("reps")
        f = reps.DECKS["python"] / f"{rid}.py"
        done = any(e.get("id") == rid for e in reps.events())
        if f.exists() and not done and reps.catalog()["by_id"].get(rid, {}).get("written_for") == d.name:
            f.unlink()
    return state(d)

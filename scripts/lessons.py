#!/usr/bin/env python3
"""What the room changed after their rounds, and what that means today.

A mock round shows things their practice log can't: a round's problem isn't in data/log.tsv, and nothing in Pair's
journal records them writing `for i in range(nums)` under pressure. So after each scored round, mockroom/coach.py
reads the scorecard and writes one lesson here:
  reps      reps to bring forward now, each with the moment in the round that calls for it
  new_reps  reps the room wrote for a gap no rep covered (checked by reps/check.py before they were kept)
  again     the round's own problem, back the next day from a blank editor in the room's practice page: NeetCode's
            next-day repetition, the same rule scripts/loop.py applies to problems that beat them
  next      once the again holds, bank problems that bend the same idea: their "slightly different problem"
The user can drop any of it from the round's report and put it back, except a rep the coach wrote that the user hasn't done yet:
dropping that one deletes it from the deck. Each drop is a line here too, so nothing is rewritten.

scripts/reps.py reads rep_pulls() the way it reads Pair's journal; scripts/loop.py reads agains() and nexts(). This
file writes only data/lessons.jsonl (the coach calls append); round folders are only read.

Usage: lessons.py           the lessons in force and what they ask today
"""
import argparse
import datetime as dt
import json
import os
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Under the Mock Room's tests (the stand-in Claude), state goes to a scratch file unless one is named, so a test can
# never write their real lessons.
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))
STATE = Path(os.environ.get("LESSONS_STATE") or (Path(tempfile.gettempdir()) / f"lessons-test-{os.getpid()}.jsonl"
                                                 if _TEST else ROOT / "data" / "lessons.jsonl"))
SESSIONS = Path(os.environ.get("MOCKROOM_SESSIONS") or ROOT / "sessions" / "mocks")
LOCK = threading.Lock()

LESSON_DAYS = 30       # a lesson older than this asks nothing more
AGAIN_FRESH_DAYS = 2   # as in loop.py: within this, a straight rewrite from blank; later, re-read the key first
MINUTES = {"fresh": 20, "old": 30}  # a round's problem is bigger than one LeetCode problem's core
GOOD = {"strong hire", "hire"}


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
        if isinstance(e, dict) and e.get("round"):
            out.append(e)
    return out


def append(ev):
    with LOCK:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        with STATE.open("a") as f:
            f.write(json.dumps(ev) + "\n")


def parse_at(stamp):
    """A stamp as local wall time without a zone. Reps write theirs with a zone and practice attempts without one;
    compared as they are, the two would raise."""
    try:
        t = dt.datetime.fromisoformat(stamp or "")
    except (TypeError, ValueError):
        return None
    return t.astimezone().replace(tzinfo=None) if t.tzinfo else t


def at_of(e):
    return parse_at(e.get("at"))


def lessons(evs=None):
    """round id -> its lesson as it stands: the newest "lesson" line for the round (working it out again replaces
    the old one), with every later drop applied. Each item keeps a `dropped` flag rather than vanishing, so the
    report can still show what was taken out."""
    evs = events() if evs is None else evs
    out = {}
    for e in evs:
        if e.get("kind") == "lesson":
            out[e["round"]] = {**e, "drops": set()}
        elif e.get("kind") in ("drop", "keep") and e["round"] in out and isinstance(e.get("item"), str):
            # "keep" is an undone drop: the user took it out, then put it back.
            (out[e["round"]]["drops"].add if e["kind"] == "drop" else out[e["round"]]["drops"].discard)(e["item"])
    for l in out.values():
        l["at_dt"] = at_of(l)
        for key, kind in (("reps", "rep"), ("new_reps", "rep"), ("next", "next")):
            l[key] = [{**x, "dropped": f"{kind}:{x.get('id') or x.get('slug')}" in l["drops"]} for x in l.get(key) or []]
        if l.get("again"):
            l["again"] = {**l["again"], "dropped": "again" in l["drops"]}
    return {k: v for k, v in out.items() if v["at_dt"]}


def in_force(day, evs=None):
    """The lessons still asking something on `day`, newest first."""
    return sorted((l for l in lessons(evs).values() if 0 <= (day - l["at_dt"].date()).days <= LESSON_DAYS),
                  key=lambda l: l["at_dt"], reverse=True)


def rep_pulls(day, evs=None):
    """rep id -> (when, the round as words, why, round id): the newest lesson that asked for each rep. reps.py
    pulls a rep forward while the user hasn't done it since that moment."""
    out = {}
    for l in in_force(day, evs):
        for x in l["reps"] + l["new_reps"]:
            if x.get("id") and not x["dropped"] and x["id"] not in out:
                out[x["id"]] = (l["at_dt"], l.get("label") or "your mock round", x.get("why") or "", l["round"])
    return out


# ---------- the round's own problem, again ----------

def practice_attempts(rid):
    """Their practice attempts on a round's problem (the room's practice page saves each with its check), oldest
    first: [(when, started from blank today, every requirement met, the answer key open while the user wrote it)]."""
    d = SESSIONS / rid / "practice"
    out = []
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            a = json.loads(f.read_text())
        except (ValueError, OSError):
            continue
        when = parse_at(a.get("at"))
        if when is None:
            continue
        reqs = (a.get("result") or {}).get("requirements") or []
        held = bool(reqs) and all(r.get("status") == "met" for r in reqs)
        out.append((when, a.get("start") == "blank", held, bool(a.get("peeked"))))
    return sorted(out)


def again_state(l, day):
    """Where a lesson's again stands on `day`, by loop.py's rules for a problem that beat them: it's owed from the
    day after the round, a day's verdict is its first try from a blank editor (a second try after the check's
    feedback is fixing, not recall), and it holds only if that try met every requirement without the answer key
    open. A try from their interview code, or from a draft started another day, isn't a redo and counts for nothing.
      cleared_at   when the first held day's try was checked (None: not yet)
      today        today's verdict, as (when, held), if the user made one before it held
      pending      it's still owed at the end of today"""
    first = l["at_dt"].date()
    verdict = {}
    for when, blank, held, peeked in practice_attempts(l["round"]):
        if blank and first < when.date() <= day:
            verdict.setdefault(when.date(), (when, held and not peeked))
    cleared = next((w for _, (w, ok) in sorted(verdict.items()) if ok), None)
    today = verdict.get(day) if cleared is None or cleared.date() >= day else None
    return {"cleared_at": cleared, "today": today, "pending": cleared is None}


def round_view(l):
    """A round's problem in the shape the loop's problems have, so Today, Practice and the CLIs show it as one."""
    title = (l.get("topic") or "").strip() or "the round's problem"
    return {"slug": None, "log_slug": None, "round": l["round"], "title": f"{title}, from {l.get('label') or 'your mock round'}",
            "difficulty": "Round", "url": f"/#/practice/{l['round']}", "category": "", "pattern": "",
            "solution_url": None}


def agains(day, evs=None):
    """The rounds whose problem is owed again: (due today, back tomorrow, done today), as loop.py's lists.
    A round today is back tomorrow, as a problem that beat them today is."""
    due, tomorrow, done = [], [], []
    for l in in_force(day, evs):
        a = l.get("again")
        if not a or a["dropped"]:
            continue
        s = again_state(l, day)
        view = round_view(l)
        if s["cleared_at"] and s["cleared_at"].date() < day:
            continue  # it held on an earlier day: later practice is just practice
        if s["today"] is not None:
            # A first blank try today is the day's verdict, as everywhere in the room.
            done.append({"kind": "again", "problem": view, "result": "accepted" if s["today"][1] else "fail",
                         "ok": s["today"][1], "fresh": (day - l["at_dt"].date()).days <= AGAIN_FRESH_DAYS})
            if not s["today"][1]:
                tomorrow.append(view)
            continue
        if not s["pending"]:
            continue
        age = (day - l["at_dt"].date()).days
        if age == 0:
            tomorrow.append(view)
            continue
        due.append({"problem": view, "tripped_on": l["at_dt"].date().isoformat(), "how": a.get("how") or "in the round",
                    "fresh": age <= AGAIN_FRESH_DAYS, "days": age,
                    "minutes": MINUTES["fresh" if age <= AGAIN_FRESH_DAYS else "old"], "round": l["round"]})
    return due, tomorrow, done


def nexts(day, evs=None):
    """Bank problems a lesson queued, open once its again holds (at once if it had none):
    [(opened at, slug, why, lesson)], newest lesson first. loop.py decides which are still to do."""
    out = []
    for l in in_force(day, evs):
        a = l.get("again")
        if a and not a["dropped"]:
            opened = again_state(l, day)["cleared_at"]
            if opened is None:
                continue
        else:
            opened = l["at_dt"]
        out += [(opened, x["slug"], x.get("why") or "", l) for x in l["next"] if x.get("slug") and not x["dropped"]]
    return out


def needs_again(verdict, mode_has_practice):
    """Does a round's problem come back? When the round didn't clear the bar and the room can check a redo."""
    return mode_has_practice and str(verdict or "").strip().lower() not in GOOD


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    ls = in_force(day)
    if not ls:
        print("No lessons in force: no scored round in the last 30 days asked for anything.")
        return
    for l in ls:
        print(f"{l['at_dt']:%b %d %H:%M} {l.get('label')}: {l.get('verdict') or ('real interview' if l.get('real') else '-')}. "
              f"{l.get('summary') or ''}")
        for x in l["reps"] + l["new_reps"]:
            print(f"  rep {x['id']}{' (written for it)' if x in l['new_reps'] else ''}{' [dropped]' if x['dropped'] else ''}: {x.get('why')}")
        if l.get("again"):
            s = again_state(l, day)
            print(f"  again: {'held ' + s['cleared_at'].strftime('%b %d') if s['cleared_at'] else 'owed'}"
                  f"{' [dropped]' if l['again']['dropped'] else ''}")
        for x in l["next"]:
            print(f"  next {x['slug']}{' [dropped]' if x['dropped'] else ''}: {x.get('why')}")


if __name__ == "__main__":
    main()

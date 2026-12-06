#!/usr/bin/env python3
"""The practice bank: one problem after another, picked for them, beyond today's queue.

The bank (data/practice.json, built by practice_build.py) is the NeetCode 250 plus about 275 problems from the
other trusted lists and from what companies ask most, each tagged with its exact pattern, the problem it builds on,
and its twist. This script reads their history (data/log.tsv, and their accepted LeetCode submissions in
data/solutions.jsonl) and picks their next problem, one at a time, at the moment the user asks for it (so a fail on one
shapes the next), in one of three ways:

  mixed    unlabeled and interleaved: patterns the user has started, weighted toward the ones that are shaky or haven't
           come up in a while, and toward what companies ask most. This is the default and the point of the page:
           spotting the pattern is the interview skill, and mixed practice is what trains it. The mixing rules hold
           over their last 10 problems: no pattern twice, at most one new pattern, a warm-up first each day, a Hard
           now and then but never two in a row, and never the same category twice running. While a core
           pattern is one the user has never tried, the new one comes sooner (at most one in 6) and is one of those.
  track    one pattern, labeled, the problem that teaches it first: for a pattern the user hasn't learned yet. A few of
           these build the idea; after that it joins the mixed stream.
  company  the problems one company asks most, unlabeled.

Results are never stored here: a solve is a row in data/log.tsv (Pair writes it on LeetCode, or the page does),
so the spaced reviews in today.py pick up anything the user hinted or failed. This file keeps only what was picked, the
pattern guesses, skips and the focus (mixed, a pattern, a company), in data/practice.jsonl. There is no set and no
end: the stream goes on until the user stops.

Usage: practice.py                 the current problem and today's
       practice.py next [--track PATTERN | --company NAME | --mixed] [--premium] [--replace]
       practice.py patterns        every pattern with their level in it
"""
import argparse
import collections
import datetime as dt
import json
import math
import os
import random
import re
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import importlib.util
import tempfile
import threading

_today = {"mtime": None, "mod": None}


def today_mod():
    """scripts/today.py (the log, the bank and the review schedule; PREP_LOG is honored there), loaded by path and
    reloaded when it changes, so a long-running server never schedules with an old copy."""
    path = Path(__file__).resolve().parent / "today.py"
    m = path.stat().st_mtime
    if _today["mtime"] != m:
        spec = importlib.util.spec_from_file_location("practice_today", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _today.update(mtime=m, mod=mod)
    return _today["mod"]

CATALOG = ROOT / "data" / "practice.json"
# Overridable so a test server's picks and guesses never land in their real file. A server running the stand-in Claude
# (MOCKROOM_CLAUDE) that names no file gets throwaway ones, the same rule solutions.py follows, so a test can't read
# their real submissions or write their real picks.
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))
_TMP = Path(tempfile.gettempdir())
STATE = Path(os.environ.get("PRACTICE_STATE") or (_TMP / f"practice-test-{os.getpid()}.jsonl" if _TEST
                                                  else ROOT / "data" / "practice.jsonl"))
SOLUTIONS = Path(os.environ.get("PAIR_SOLUTIONS") or (_TMP / f"pair-solutions-test-{os.getpid()}.jsonl" if _TEST
                                                      else ROOT / "data" / "solutions.jsonl"))

GOAL = 300  # problems to aim for in all
WINDOW = 10  # the mixing rules look back this many problems
# While a core pattern is still one the user has never tried, a new pattern comes sooner and it's one of those: a real
# round can open with a core pattern (a matrix traversal, say) the user has never touched. No core pattern stays unseen.
STRETCH_CHANCE, GAP_STRETCH_CHANCE, GAP_WINDOW = 0.15, 0.35, 6
# How much each result says the user can do the pattern. "seen" is an old solve (Java, before this system) and an accepted
# LeetCode submission with no log row is the same kind of evidence: the user did it once, unwatched.
SCORE = {"cold": 1.0, "recall": 1.0, "hint": 0.5, "fail": 0.0, "seen": 0.6, "accepted": 0.6}
SOLVED = {"cold", "recall", "hint", "seen", "accepted"}
HALF_LIFE = 30  # days; an old solve still counts, but less than last week's
DIFF_RANK = {"Easy": 0, "Medium": 1, "Hard": 2}
CATEGORIES = ["Arrays & Hashing", "Two Pointers", "Sliding Window", "Stack", "Binary Search", "Linked List", "Trees",
              "Tries", "Heap / Priority Queue", "Backtracking", "Graphs", "Advanced Graphs", "1-D Dynamic Programming",
              "2-D Dynamic Programming", "Greedy", "Intervals", "Math & Geometry", "Bit Manipulation"]

_cache = {"mtime": None, "data": None}


def catalog():
    m = CATALOG.stat().st_mtime
    if _cache["mtime"] != m:
        d = json.loads(CATALOG.read_text())
        d["by_slug"] = {p["slug"]: p for p in d["problems"]}
        d["by_pattern"] = {p["id"]: p for p in d["patterns"]}
        _cache.update(mtime=m, data=d)
    return _cache["data"]


def log_slug(p):
    """The key data/log.tsv uses for a problem: NeetCode's slug, or LeetCode's for a problem NeetCode doesn't host."""
    return p["nc"] or p["slug"]


def url(p):
    if p.get("neetcode_only"):
        return f"https://neetcode.io/problems/{p['nc']}/question"
    return f"https://leetcode.com/problems/{p['slug']}/"


# ---------- their history ----------

def history(submissions=True):
    """LeetCode slug -> their attempts, oldest first: [(date, result, minutes)]. Log rows first; an accepted submission
    counts only for a problem with no log row (Pair's log is the better record of how a solve went).
    submissions=False gives the log alone: a picked problem is done only when it's logged, so a solve the user didn't log
    (Pair's card dismissed, or Pair off) still asks how it went, and its hint or fail still reaches the reviews."""
    cat = catalog()
    by_log = {log_slug(p): p["slug"] for p in cat["problems"]}
    out = collections.defaultdict(list)
    for a in today_mod().attempts(today_mod().load_log()):
        s = by_log.get(a["slug"])
        if s:
            out[s].append((dt.date.fromisoformat(a["date"]), a["result"], a.get("minutes") or ""))
    if not submissions:
        for s in out:
            out[s].sort(key=lambda a: a[0])
        return out
    try:
        lines = SOLUTIONS.read_text().splitlines()
    except OSError:
        lines = []
    first_accept = {}
    for line in lines:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        s = r.get("slug")
        if r.get("status") == "Accepted" and s in cat["by_slug"]:
            when = dt.date.fromtimestamp(r["at"]) if r.get("at") else dt.date(2025, 1, 1)
            first_accept[s] = min(first_accept.get(s, when), when)
    for s, when in first_accept.items():
        if s not in out:
            out[s] = [(when, "accepted", "")]
    for s in out:
        out[s].sort(key=lambda a: a[0])
    return out


def mastery(hist, day):
    """Per pattern: how well the user does it, from every attempt on its problems, recent ones weighing more.

    A prior of one half-right attempt keeps a single lucky (or unlucky) solve from deciding a level.
    """
    cat = catalog()
    acc = {p["id"]: {"num": 0.5, "den": 1.0, "tried": 0, "clean": 0, "last": None, "worked": 0} for p in cat["patterns"]}
    for s, tries in hist.items():
        p = cat["by_slug"][s]
        m = acc[p["pattern"]]
        m["tried"] += 1
        # The first try of each day counts; a second approach the same day is practice, not a new verdict.
        # (an old import on the same day doesn't hide a real attempt: only real tries are compared)
        firsts, prev = [], None
        for a in tries:
            if a[1] in ("seen", "accepted") or a[0] != prev:
                firsts.append(a)
            if a[1] not in ("seen", "accepted"):
                prev = a[0]
        m["clean"] += firsts[-1][1] in ("cold", "recall")
        for when, result, _ in firsts:
            if result in ("seen", "accepted"):
                # An old solve (watched or done long before this system) says it was once done, not that the user can do
                # it now: a little weight, no decay from the day it was imported.
                w = 0.25
            else:
                w = max(0.25, 0.5 ** ((day - when).days / HALF_LIFE))
                m["worked"] += 1
            m["num"] += SCORE.get(result, 0.5) * w
            m["den"] += w
            m["last"] = max(m["last"] or when, when)
    out = {}
    for pid, m in acc.items():
        score = m["num"] / m["den"]
        level = ("new" if not m["tried"] else "untested" if not m["worked"] else
                 "shaky" if score < 0.5 else "okay" if score < 0.75 else "strong")
        out[pid] = {"score": round(score, 2), "tried": m["tried"], "clean": m["clean"], "last": m["last"], "level": level}
    return out


# ---------- choosing problems: who is ready for what ----------

# ---------- how hard: a level that fits what the user can do now ----------
#
# NeetCode's account (research/reps/README.md): easy problems are what solidify the basics, and the bar for being
# ready is "a medium problem that you've never seen before in 20 to 25 minutes". Practice is most useful at the
# edge of what the user can do, where most attempts succeed and some don't (about 85% right is where learning is fastest
# in Wilson et al. 2019's models). So the mix moves with their results on problems the user tried for the first time,
# rather than handing a Medium-heavy interview mix to someone still taking hints on Easies.

RECENT_FIRSTS = 12  # first tries per difficulty that set the level (new ones and redos, each)
OLD_WEIGHT, OLD_CAP = 0.25, 1.0  # a redo of an old solve counts a quarter, and all of them together at most one
# How much each kind of first try says the user can do a problem of that difficulty: Python questions only ("syntax") are
# most of the way to solving it; real hints are under half.
HELP_SCORE = {"alone": 1.0, "syntax": 0.8, "hint": 0.4, "answer": 0.0}
HINT_COUNT = re.compile(r"(\d+) hints?\b")
LEVELS = [
    # (name, Easy share, Hard share, gentlest Mediums only: minimum LeetCode acceptance, or None)
    {"id": 1, "name": "Easies first, then gentle Mediums", "easy": 0.6, "hard": 0.0, "gentle": 60},
    {"id": 2, "name": "Mostly Mediums, the gentler ones", "easy": 0.3, "hard": 0.0, "gentle": 52},
    {"id": 3, "name": "Mediums", "easy": 0.1, "hard": 0.05, "gentle": None},
    {"id": 4, "name": "The interview mix", "easy": 0.04, "hard": None, "gentle": None},  # Hard share: see choose()
]


def _minutes(m):
    try:
        return float(m)
    except (TypeError, ValueError):
        return None


def first_attempts(hist=None):
    """Per difficulty, their first try at each problem, oldest first, as dicts: {date, slug, result, help, minutes, new}.

    - Only first tries: a recall check (two minutes of "do I still know it") isn't an attempt, and a second try the
      same day is practice, so neither stands in for how the first try went.
    - help: "alone" (cold), "syntax" (Pair's log says hint but 0 real hints: the user only asked Python questions),
      "hint" (real hints) or "answer" (fail).
    - new: the user had never solved it before in any way: no imported old solve, no accepted LeetCode submission from
      before (their LeetCode history counts even once the problem also has log rows).
    - minutes: the log's, or None when it can't be right (over 3 hours, or more than three times the bar with no
      activity data; Pair's old clock counted a tab left open overnight)."""
    cat = catalog()
    by_log = {log_slug(p): p for p in cat["problems"]}
    rows = today_mod().attempts(today_mod().load_log())
    before = collections.defaultdict(lambda: dt.date.max)  # slug -> first date the user had solved it some other way
    for a in rows:
        p = by_log.get(a["slug"])
        if p and a["result"] == "seen":
            before[p["slug"]] = min(before[p["slug"]], dt.date.fromisoformat(a["date"]))
    for s, when in accepted_dates().items():
        # An accepted submission the evening before the log row is the same solve, logged after midnight.
        before[s] = min(before[s], when + dt.timedelta(days=1))
    firsts = {}
    for a in rows:
        p = by_log.get(a["slug"])
        if not p or a["result"] not in ("cold", "hint", "fail") or p["slug"] in firsts:
            continue
        d = dt.date.fromisoformat(a["date"])
        m = HINT_COUNT.search(a.get("note") or "")
        help_ = {"cold": "alone", "fail": "answer"}.get(a["result"]) or (
            "syntax" if m and int(m.group(1)) == 0 else "hint")
        mins = _minutes(a.get("minutes"))
        if mins is not None and mins > 180:
            mins = None
        firsts[p["slug"]] = {"date": d, "slug": p["slug"], "result": a["result"], "help": help_, "minutes": mins,
                             "new": before[p["slug"]] >= d, "active": (p["slug"], d) in active_days()}
    out = collections.defaultdict(list)
    for f in firsts.values():
        out[cat["by_slug"][f["slug"]]["difficulty"]].append(f)
    for k in out:
        out[k].sort(key=lambda a: a["date"])
    return out


def active_days():
    """(LeetCode slug, date) of attempts whose minutes are active minutes (Pair logged them with activity data), so a
    long time on one is real, not a tab left open."""
    path = Path(os.environ.get("ACTIVITY_LOG") or (_TMP / f"activity-test-{os.getpid()}.jsonl" if _TEST
                                                   else ROOT / "data" / "activity.jsonl"))
    out = set()
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            e = json.loads(line)
            if e.get("kind") == "attempt" and e.get("active"):
                out.add((e["slug"], dt.datetime.fromisoformat(e["at"]).date()))
        except (ValueError, KeyError, TypeError):
            continue
    return out


def accepted_dates():
    """LeetCode slug -> the first day the user had an accepted submission for it (data/solutions.jsonl)."""
    out = {}
    try:
        lines = SOLUTIONS.read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("status") == "Accepted" and r.get("slug"):
            when = dt.date.fromtimestamp(r["at"]) if r.get("at") else dt.date(2025, 1, 1)
            out[r["slug"]] = min(out.get(r["slug"], when), when)
    return out


def ability(firsts):
    """Per difficulty: a score from 0 to 1 and how many new problems it rests on. New problems count fully; redos of
    old solves count a quarter each and a single new problem at most in all (they say little about a problem the user has
    never seen); a prior of one half-right attempt keeps a lucky day from deciding it."""
    out = {}
    for diff in ("Easy", "Medium", "Hard"):
        xs = firsts.get(diff, [])
        new = [a for a in xs if a["new"]][-RECENT_FIRSTS:]
        old = [a for a in xs if not a["new"]][-RECENT_FIRSTS:]
        w_old = min(OLD_WEIGHT, OLD_CAP / len(old)) if old else 0
        num = sum(HELP_SCORE[a["help"]] for a in new) + w_old * sum(HELP_SCORE[a["help"]] for a in old) + 0.5
        den = len(new) + w_old * len(old) + 1
        out[diff] = {"score": round(num / den, 2), "new": len(new), "redone": len(old),
                     "alone": sum(1 for a in new if a["help"] == "alone"),
                     "syntax": sum(1 for a in new if a["help"] == "syntax")}
    return out


def target_level(ab):
    """The level their results point to, before the one-step-a-day rule. Each step up needs enough new problems."""
    e, m = ab["Easy"], ab["Medium"]
    if m["score"] >= 0.75 and m["new"] >= 5:
        return 4
    if m["score"] >= 0.55 and m["new"] >= 3:
        return 3
    if (e["score"] >= 0.7 and e["new"] >= 4) or (m["score"] >= 0.5 and m["new"] >= 2):
        return 2
    return 1


def holds(level, ab):
    """Whether their results still support a level the user's at (a margin below the bar to get there, so one bad problem
    doesn't drop them)."""
    e, m = ab["Easy"], ab["Medium"]
    return {1: True, 2: e["score"] >= 0.6 or m["score"] >= 0.4, 3: m["score"] >= 0.45, 4: m["score"] >= 0.65}[level]


def level_for(hist=None, evs=None, day=None, write=False):
    """The level the stream picks at now, with the numbers behind it. It moves at most one step a day: up when their
    results point higher, down only when they no longer hold the level the user's at. write=True records a change in
    data/practice.jsonl (a "level" event), so the next day starts from it."""
    day = day or dt.date.today()
    firsts = first_attempts(hist)
    ab = ability(firsts)
    evs = events() if evs is None else evs
    changes = [e for e in evs if e.get("kind") == "level"]
    current = changes[-1]["level"] if changes else None
    target = target_level(ab)
    if current is None:
        lv_id = target
    elif changes and local_date(changes[-1]["at"]) >= day:
        lv_id = current  # it moved today already
    elif target > current:
        lv_id = current + 1
    elif not holds(current, ab):
        lv_id = current - 1
    else:
        lv_id = current
    if write and lv_id != current:
        with LOCK:
            # Decided again inside the lock, on the file as it is now: two pages loading at once write one change.
            last = [e for e in events() if e.get("kind") == "level"]
            if (last[-1]["level"] if last else None) == current:
                append({"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "kind": "level",
                        "level": lv_id, "from": current, "easy": ab["Easy"]["score"], "medium": ab["Medium"]["score"]})
    lv = LEVELS[lv_id - 1]
    up = {1: "Next level: 2 new Mediums scoring 50%+, or 4 new Easies scoring 70%+.",
          2: "Next level: 3 new Mediums scoring 55%+.",
          3: "Next level: 5 new Mediums scoring 75%+.",
          4: "Top level."}[lv_id]
    return {**lv, "target": target, "since": changes[-1]["at"][:10] if changes else None,
            "easy_score": ab["Easy"]["score"], "easy_new": ab["Easy"]["new"], "easy_redone": ab["Easy"]["redone"],
            "medium_score": ab["Medium"]["score"], "medium_new": ab["Medium"]["new"],
            "medium_redone": ab["Medium"]["redone"], "up": up}


def benchmark(hist=None, n=10):
    """NeetCode's bar: Mediums new to them, solved without an algorithm hint, within 25 minutes (Easies: 15), over
    their last n new ones. Python questions to Pair don't count against them (in a real round you can ask about syntax
    too); an attempt whose time can't be trusted (Pair's old clock, a tab left open) is counted apart, not as slow."""
    firsts = first_attempts(hist)
    out = {}
    for diff, limit in (("Medium", 25), ("Easy", 15)):
        xs = [a for a in firsts.get(diff, []) if a["new"]][-n:]
        solved = [a for a in xs if a["help"] in ("alone", "syntax")]
        # A time over three times the bar with no activity data is Pair's old clock (a tab left open), not their time.
        timed = [a for a in solved if a["minutes"] is not None and (a["active"] or a["minutes"] <= 3 * limit)]
        out[diff.lower()] = {"limit": limit, "tried": len(xs),
                             "made": sum(1 for a in timed if a["minutes"] <= limit),
                             "made_alone": sum(1 for a in timed if a["minutes"] <= limit and a["help"] == "alone"),
                             "solved": len(solved), "untimed": len(solved) - len(timed),
                             "slow": sum(1 for a in timed if a["minutes"] > limit)}
    return out


def readiness(p, hist, mast):
    """ready: the user has done this pattern, or the problem it builds on. stretch: a new pattern in a category the user has
    started (at most one in any ten, as a nudge). locked: nothing the user has done leads here yet."""
    if mast[p["pattern"]]["tried"] or any(b in hist for b in p["builds_on"]):
        return "ready"
    cat = catalog()
    started = {cat["by_slug"][s]["category"] for s in hist}
    return "stretch" if p["category"] in started else "locked"


def reason(p, hist, mast, day, slot):
    """Why the user got this problem, in their terms. Shown once it's done, so it can name the pattern."""
    cat = catalog()
    m, name = mast[p["pattern"]], cat["by_pattern"][p["pattern"]]["name"]
    if slot == "stretch":
        return f"A new pattern, next to what you know in {p['category']}."
    if slot == "warmup":
        return "Warm-up: an easier one to start the day."
    done = [b for b in p["builds_on"] if b in hist]
    if done:
        b = cat["by_slug"][done[0]]
        last = hist[done[0]][-1][1]
        how = {"cold": "solved cold", "recall": "recalled", "hint": "needed a hint", "fail": "failed",
               "seen": "solved before", "accepted": "solved on LeetCode"}[last]
        return f"A variation of {b['title']} (you {how})."
    if m["level"] == "shaky":
        return f"{name} is shaky for you."
    gap = (day - m["last"]).days if m["last"] else None
    if gap and gap >= 14:
        return f"No {name} in {gap} days."
    if p["asked"] >= 85:
        return f"One of the most asked: {p['companies']} companies tag it."
    return f"Widely asked: {p['companies']} companies, on {len(p['lists'])} lists."


def weight(p, mast, day):
    """How strongly to prefer this problem in the mixed stream. Each factor is gentle, so nothing gets starved."""
    m = mast[p["pattern"]]
    asked = 0.25 + 0.75 * p["asked"] / 100          # what companies ask
    need = 1.35 - m["score"]                         # shaky patterns more than strong ones
    gap = (day - m["last"]).days if m["last"] else 21
    space = 1 + 0.6 * min(gap, 21) / 21              # patterns that haven't come up lately
    lists = 1 + 0.08 * len(p["lists"])               # vetted by more of the trusted lists
    return asked * need * space * lists


def revealed(evs):
    """Every problem whose pattern the user has been shown without solving it: a skip (even one undone since), or any
    problem handed to them on a labeled pattern track (even one the user swapped away). It never comes back unlabeled, and a
    guess on it would mean nothing."""
    return ({e.get("slug") for e in evs if e.get("kind") == "skip"}
            | {e.get("slug") for e in evs if e.get("kind") == "pick" and e.get("mode") == "track"})


def queued_today(day):
    """Today's new problems and mixed problem, which Today already shows (labeled, for the new ones)."""
    try:
        q = today_mod().build_queue(day)
        return {f["problem"]["leetcode_slug"] for f in q["fresh"]} | ({q["mixed"]["leetcode_slug"]} if q["mixed"] else set())
    except Exception:  # a hand-edited map mid-change shouldn't stop practice
        return set()


_loop = {"mtime": None, "mod": None}


def loop_mod():
    """scripts/loop.py (agains and their siblings), loaded by path and reloaded when it changes."""
    path = Path(__file__).resolve().parent / "loop.py"
    m = path.stat().st_mtime
    if _loop["mtime"] != m:
        spec = importlib.util.spec_from_file_location("practice_loop", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _loop.update(mtime=m, mod=mod)
    return _loop["mod"]


def loop_nexts(day):
    """The siblings the loop is offering (it names them, so the stream mustn't hand one out unlabeled)."""
    try:
        return {n["problem"]["slug"] for n in loop_mod().state(day)["next"]}
    except Exception:  # the loop is extra; a stream that can't read it still works
        return set()


def pool(hist, mast, day, evs, premium):
    """Problems the user could get next: never attempted, never skipped, not in today's queue already, and not a sibling
    the loop is offering them by name."""
    cat = catalog()
    skips = revealed(evs)
    queued = queued_today(day) | loop_nexts(day)
    return [p for p in cat["problems"] if p["slug"] not in hist and p["slug"] not in skips
            and p["slug"] not in queued and (premium or not p["premium"])]


def solved_mediums(hist):
    cat = catalog()
    return sum(1 for s, t in hist.items() if cat["by_slug"][s]["difficulty"] == "Medium" and t[-1][1] in SOLVED)


def companies():
    """Companies worth a company set: majors with at least 15 problems in the bank tagged by them."""
    c = collections.Counter(k for p in catalog()["problems"] for k in p["at"])
    return [k for k in catalog()["majors"] if c[k] >= 15]



# ---------- state: picks, guesses, skips, focus ----------
#
# data/practice.jsonl is append-only. Each line is one event:
#   pick   {"id", "slug", "mode", "key", "slot", "why", "new"}  a problem handed to them; the newest pick is "current"
#   drop   {"pick"}                                            a pick replaced before the user saw its pattern (it can come back)
#   guess  {"pick", "slug", "guess"}                           their first guess at the category is the one that counts
#   skip / unskip {"pick", "slug"}                             a skip shows the pattern
#   focus  {"mode", "key", "premium"}                          what the next picks draw from
# Whether a pick is done comes from data/log.tsv, never from here.

def events():
    try:
        lines = STATE.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def local_date(stamp):
    """The local calendar date of an event's timestamp, whatever offset wrote it (log dates are local)."""
    try:
        return dt.datetime.fromisoformat(stamp).astimezone().date()
    except (TypeError, ValueError):
        return dt.date.fromisoformat(str(stamp)[:10])


def append(ev):
    ev = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **ev}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with STATE.open("a") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return ev


# One change at a time: the server answers requests on threads, and a Pair log racing the page's Next must not pick
# twice. (A reload of this module makes a new lock, which only matters if a request is mid-flight during the edit.)
LOCK = threading.RLock()


def migrate(evs):
    """Practice used to hand out sets of ten. A file with sets and no picks becomes a stream: each set problem logged
    since its set became a pick (finished), then the first unfinished one becomes the current pick; the rest go back
    in the pool. Guesses and skips move with their problems. Returns the events, re-read if anything changed."""
    if any(e.get("kind") == "pick" for e in evs) or not any(e.get("kind") == "set" for e in evs):
        return evs
    sets = [e for e in evs if e.get("kind") == "set"]
    logged = history(submissions=False)
    out, cur = [], None
    for st in sets:
        since = local_date(st["at"])
        for it in st.get("items", []):
            done = any(a[0] >= since for a in logged.get(it.get("slug"), []))
            if done or st is sets[-1]:
                out.append((st, it, done))
    latest_open = next(((st, it) for st, it, done in out if not done and st is sets[-1]), None)
    keep = [(st, it) for st, it, done in out if done] + ([latest_open] if latest_open else [])
    for st, it in keep:
        pid = secrets.token_hex(4)
        append({"at": st["at"], "kind": "pick", "id": pid, "slug": it["slug"], "mode": st.get("mode", "mixed"),
                "key": st.get("key"), "slot": it.get("slot", "core"), "why": it.get("why", ""), "new": False,
                "migrated": st.get("id")})
        for e in evs:
            if e.get("kind") in ("guess", "skip", "unskip") and e.get("set") == st["id"] and e.get("slug") == it["slug"]:
                append({**{k: v for k, v in e.items() if k != "set"}, "pick": pid})
    premium = next((e["premium"] for e in reversed(evs) if e.get("kind") == "settings" and "premium" in e), None)
    if premium:
        append({"kind": "focus", "mode": "mixed", "key": None, "premium": True})
    return events()


def focus(evs):
    f = {"mode": "mixed", "key": None, "premium": False}
    for e in evs:
        if e.get("kind") == "focus":
            f.update({k: e[k] for k in ("mode", "key", "premium") if k in e})
    if f["mode"] not in ("mixed", "track", "company"):
        f.update(mode="mixed", key=None)
    return f


def picks(evs):
    """Every pick still standing, oldest first (a dropped pick never happened, as far as the mixing rules go), and
    only problems still in the bank (a rebuild that drops one mustn't freeze the stream on it)."""
    dropped = {e.get("pick") for e in evs if e.get("kind") == "drop"}
    bank = catalog()["by_slug"]
    return [e for e in evs if e.get("kind") == "pick" and e.get("id") not in dropped and e.get("slug") in bank]


def skipped_picks(evs):
    """Pick id -> the day it was skipped, for picks skipped and not un-skipped since."""
    out = {}
    for e in evs:
        if e.get("kind") == "skip":
            out[e.get("pick")] = local_date(e["at"])
        elif e.get("kind") == "unskip":
            out.pop(e.get("pick"), None)
    return out


def pick_state(pk, logged, skips):
    """(state, result, minutes, finished date) of one pick: done once a log row for it is dated on or after the
    pick. A skip counts as finished on the day of the skip."""
    since = local_date(pk["at"])
    tries = [a for a in logged.get(pk["slug"], []) if a[0] >= since]
    if tries:
        return "done", tries[-1][1], tries[-1][2], tries[-1][0]
    if pk["id"] in skips:
        return "skipped", None, "", skips[pk["id"]]
    return "todo", None, "", None


# ---------- choosing the next problem ----------

def track_ladder(pattern, premium):
    """One pattern's problems in teaching order: the anchor (which builds on nothing else in the pattern) before its
    variations, then Easy to Hard, the most asked first."""
    cat = catalog()
    if pattern not in cat["by_pattern"]:
        raise ValueError(f"no pattern called {pattern!r}")
    probs = {p["slug"]: p for p in cat["problems"] if p["pattern"] == pattern}

    def depth(p, seen=()):
        inner = [probs[b] for b in p["builds_on"] if b in probs and b not in seen]
        return 1 + max(depth(b, seen + (p["slug"],)) for b in inner) if inner else 0

    return sorted((p for p in probs.values() if premium or not p["premium"]),
                  key=lambda p: (depth(p), DIFF_RANK[p["difficulty"]], -p["asked"]))


def choose(mode, key, premium, hist, mast, day, evs, rng, exclude=()):
    """The next problem and its slot (warmup, core, stretch, track, company). The rules look back over the last
    WINDOW picks, so the stream stays interleaved however long the user keeps going:
      - no pattern twice in the window, and never the previous problem's category (telling similar-looking problems
        apart is the skill being trained), at most two of one category;
      - at most one pattern new to them in the window, and it starts at that pattern's anchor problem;
      - the day's first problem is a warm-up (an Easy that companies actually ask); after that mostly Mediums, a Hard
        about one time in seven (one in four once the user has 100 Mediums, per interviewing.io), never two Hards running.
    Each rule relaxes, in that order, only if nothing at all satisfies it."""
    cat = catalog()
    standing = picks(evs)
    recent = [cat["by_slug"][pk["slug"]] for pk in standing[-WINDOW:] if pk["slug"] in cat["by_slug"]]
    taken = {pk["slug"] for pk in standing} | set(exclude)  # a problem is handed out once; "exclude": just swapped away
    cands = [p for p in pool(hist, mast, day, evs, premium) if p["slug"] not in taken]

    if mode == "track":
        queued = queued_today(day)
        nxt = next((p for p in track_ladder(key, premium) if p["slug"] not in hist and p["slug"] not in taken
                    and p["slug"] not in queued), None)
        if not nxt:
            raise ValueError(f"nothing left in {cat['by_pattern'][key]['name']}")
        return nxt, "track"

    if mode == "company":
        if key not in companies():
            raise ValueError(f"no company called {key!r} here")
        comp = sorted((p for p in cands if key in p["at"]), key=lambda p: (-p["at"][key], -p["asked"]))
        if not comp:
            raise ValueError(f"nothing left that {key} tags")
        used = {p["pattern"] for p in recent}
        prev_cat = recent[-1]["category"] if recent else None
        top = comp[:15]  # stay near the top of the company's list
        for ok in (lambda p: p["pattern"] not in used and p["category"] != prev_cat,
                   lambda p: p["pattern"] not in used, lambda p: True):
            fit = [p for p in top if ok(p)] or [p for p in comp if ok(p)]
            if fit:
                return fit[0], "company"

    ready = [p for p in cands if readiness(p, hist, mast) == "ready"]
    stretch = [p for p in cands if readiness(p, hist, mast) == "stretch"]
    if not ready and not stretch:
        # No history at all yet: start from the anchors (problems that build on nothing), the most asked first.
        ready = [p for p in cands if not p["builds_on"] and p["difficulty"] != "Hard"]
    if not ready and not stretch:
        raise ValueError("nothing left to pick with these settings")

    fresh = {pid for pid, m in mast.items() if not m["tried"]}
    gaps = {pid for pid in fresh if cat["by_pattern"][pid]["tier"] == "core"}
    # With no history at all everything is new, so the one-new-pattern rule would stop the stream after one problem.
    new_in_window = bool(hist) and any(pk.get("new") for pk in standing[-(GAP_WINDOW if gaps else WINDOW):])
    today = [pk for pk in standing if local_date(pk["at"]) == day]
    prev = recent[-1] if recent else None
    per_cat = collections.Counter(p["category"] for p in recent)

    lv = level_for(hist, evs, day)
    # A new pattern, now and then, while none is in the window yet (never as the day's warm-up). Below the interview
    # mix, its anchor is an Easy or one of the gentler Mediums too, when there is one.
    if hist and today and not new_in_window and len(standing) >= 2 and stretch and \
            rng.random() < (GAP_STRETCH_CHANCE if gaps else STRETCH_CHANCE):
        anchors = [p for p in stretch if p["difficulty"] != "Hard" and per_cat[p["category"]] < 2 and not any(
            cat["by_slug"][b]["pattern"] == p["pattern"] for b in p["builds_on"])]
        anchors = [p for p in anchors if p["pattern"] in gaps] or anchors
        if lv["gentle"]:
            anchors = [p for p in anchors if p["difficulty"] == "Easy" or (p.get("acceptance") or 0) >= lv["gentle"]] or anchors
        fit = [p for p in anchors if not prev or p["category"] != prev["category"]] or anchors
        if fit:
            return rng.choices(fit, weights=[weight(p, mast, day) for p in fit])[0], "stretch"

    if not today:
        want, slot = "Easy", "warmup"
    else:
        hard_share = lv["hard"] if lv["hard"] is not None else (0.25 if solved_mediums(hist) >= 100 else 0.15)
        hards = sum(p["difficulty"] == "Hard" for p in recent)
        prev_hard = bool(prev) and prev["difficulty"] == "Hard"
        r = rng.random()
        want = ("Hard" if hard_share and not prev_hard and hards < max(1, round(WINDOW * hard_share)) and r < hard_share
                else "Easy" if r > 1 - lv["easy"] else "Medium")
        slot = "core"
    # A variation whose own pattern is new counts as the window's one new pattern.
    group = [p for p in ready if not new_in_window or p["pattern"] not in fresh]
    if want == "Easy" and slot == "warmup":
        group = [p for p in group if p["difficulty"] == "Easy" and p["asked"] >= 40] or group

    used = [p["pattern"] for p in recent]
    prev_cat = prev["category"] if prev else None
    rules = [
        lambda p: p["pattern"] not in used and p["category"] != prev_cat and per_cat[p["category"]] < 2,
        lambda p: p["pattern"] not in used[-5:] and p["category"] != prev_cat,
        lambda p: not prev or p["pattern"] != prev["pattern"],
        lambda p: True,
    ]
    # Below the interview mix, no Hard unless nothing else is left, and Mediums from the gentler end first.
    order = [want, "Medium", "Easy"] + (["Hard"] if lv["hard"] != 0 else [])
    for ok in rules:
        for diff in dict.fromkeys(order):
            fit = [p for p in group if p["difficulty"] == diff and ok(p)]
            if diff == "Medium" and lv["gentle"]:
                fit = [p for p in fit if (p.get("acceptance") or 0) >= lv["gentle"]] or fit
            if fit:
                p = rng.choices(fit, weights=[weight(p, mast, day) for p in fit])[0]
                return p, (slot if p["difficulty"] == "Easy" or slot != "warmup" else "core")
    if lv["hard"] == 0:  # only Hards are left: better one of those than nothing
        fit = [p for p in group if p["difficulty"] == "Hard"]
        if fit:
            return rng.choices(fit, weights=[weight(p, mast, day) for p in fit])[0], "core"
    raise ValueError("nothing left to pick with these settings")


def next_problem(mode=None, key=None, premium=None, replace=False, day=None, seed=None, by=None):
    """The problem to do now. If the current one is still open it stays (unless replace=True, which puts it back
    in the pool: the user hasn't seen its pattern, so nothing is lost). Otherwise a new one is picked from their history as it
    is this moment. mode, key and premium change the focus for this and later picks.

    Nothing is written unless a problem was actually picked: a switch to an exhausted pattern leaves the open problem
    and the old focus exactly as they were. by="pair" marks a pick Pair made right after a log, so undoing that log
    can take it back."""
    with LOCK:
        evs = migrate(events())
        f = focus(evs)
        new = dict(f)
        if mode is not None or premium is not None:
            new = {"mode": mode or f["mode"], "key": key if mode else f["key"],
                   "premium": f["premium"] if premium is None else bool(premium)}
            if new["mode"] == "mixed":
                new["key"] = None
            if new["mode"] == "track":
                track_ladder(new["key"], new["premium"])  # validates the pattern
            if new["mode"] == "company" and new["key"] not in companies():
                raise ValueError(f"no company called {new['key']!r} here")
        logged = history(submissions=False)
        standing = picks(evs)
        cur = standing[-1] if standing else None
        drop = None
        if cur:
            cur_view = stream(evs, logged=logged)[-1]
            if cur_view["state"] == "todo":
                if not replace:
                    if new != f:
                        append({"kind": "focus", **new})
                    return cur
                if cur_view["accepted"]:
                    raise ValueError("LeetCode accepted this one; log how it went first")
                drop = cur
        day = day or dt.date.today()
        hist = history()
        mast = mastery(hist, day)
        rng = random.Random(seed if seed is not None else secrets.randbits(64))
        # Pick as if the swap had happened, but write nothing until a pick exists.
        trial = [e for e in evs if not (drop and e.get("kind") == "pick" and e.get("id") == drop["id"])]
        p, slot = choose(new["mode"], new["key"], new["premium"], hist, mast, day, trial, rng,
                         exclude={drop["slug"]} if drop else ())
        if new != f:
            append({"kind": "focus", **new})
        if drop:
            append({"kind": "drop", "pick": drop["id"]})
        pick = {"kind": "pick", "id": secrets.token_hex(4), "slug": p["slug"], "mode": new["mode"], "key": new["key"],
                "slot": slot, "why": reason(p, hist, mast, day, slot), "new": not mast[p["pattern"]]["tried"]}
        if by:
            pick["by"] = by
        return append(pick)


def take_back_advance(slug):
    """Pair's log was undone: if the newest pick is the one Pair made right after logging `slug`, and the user hasn't
    touched it (no guess, no skip, nothing logged), drop it, so the stream is back to `slug` being open."""
    with LOCK:
        evs = events()
        standing = picks(evs)
        if len(standing) < 2 or standing[-1].get("by") != "pair" or standing[-2]["slug"] != slug:
            return False
        last = standing[-1]
        if any(e.get("pick") == last["id"] for e in evs if e.get("kind") in ("guess", "skip")):
            return False
        if stream(evs)[-1]["state"] != "todo":
            return False
        append({"kind": "drop", "pick": last["id"]})
        return True


# ---------- what the page and Pair see ----------

def item_view(pk, hist, logged, guesses, skips, seen_pattern, cat):
    p = cat["by_slug"][pk["slug"]]
    state, result, minutes, finished = pick_state(pk, logged, skips)
    # Skipped once and put back: still open, but the user has seen the pattern, so nothing asks them to name it.
    seen = state == "todo" and pk["slug"] in seen_pattern
    # LeetCode accepted it but nothing was logged: still open, so the page can ask how it went.
    since = local_date(pk["at"])
    accepted = state == "todo" and any(a[1] == "accepted" and a[0] >= since for a in hist.get(p["slug"], []))
    pat = cat["by_pattern"][p["pattern"]]
    guess = guesses.get(pk["id"])
    out = {"id": pk["id"], "at": pk["at"], "slug": p["slug"], "title": p["title"], "difficulty": p["difficulty"],
           "acceptance": p.get("acceptance"),
           "url": url(p), "site": "NeetCode" if p.get("neetcode_only") else "LeetCode", "mode": pk.get("mode", "mixed"),
           "premium": p["premium"], "state": state, "result": result, "accepted": accepted, "seen": seen,
           "minutes": minutes, "guess": guess, "finished": finished.isoformat() if finished else None,
           # Everything below names the pattern. The page keeps it folded until the user's done, skipped, or asks.
           "reveal": {
               "pattern": pat["name"], "pattern_id": pat["id"], "category": p["category"], "signal": pat["signal"],
               "twist": p["twist"], "why": pk.get("why", ""),
               "right": None if not guess else guess in (p["category"], pat["category"]),
               "builds_on": [{"title": cat["by_slug"][b]["title"], "url": url(cat["by_slug"][b]),
                              "result": hist[b][-1][1] if b in hist else None} for b in p["builds_on"]],
               "companies": p["companies"], "at": sorted(p["at"].items(), key=lambda x: -x[1])[:5],
               "lists": [cat["lists"][k] for k in p["lists"] if k in cat["lists"]],
               "solutions": f"https://leetcode.com/problems/{p['slug']}/solutions/",
               "video": (f"https://neetcode.io/problems/{p['nc']}/question" if p["nc"]
                         else "https://www.youtube.com/results?search_query=" + "+".join(f"leetcode {p['title']}".split())),
           }}
    if pk.get("mode") == "track":
        out["label"] = pat["name"]
    return out


def stream(evs=None, hist=None, logged=None):
    """Every standing pick as the page shows it, oldest first."""
    cat = catalog()
    evs = events() if evs is None else evs
    hist = history() if hist is None else hist
    logged = history(submissions=False) if logged is None else logged
    guesses = {}
    for e in evs:
        if e.get("kind") == "guess":
            guesses.setdefault(e.get("pick"), e.get("guess"))  # the first one counts (see guess())
    skips, seen = skipped_picks(evs), revealed(evs)
    items = [item_view(pk, hist, logged, guesses, skips, seen, cat) for pk in picks(evs)]
    for it in items:
        it["current"] = False
    if items:
        items[-1]["current"] = True
    return items


def status(day=None):
    day = day or dt.date.today()
    cat = catalog()
    with LOCK:
        evs = migrate(events())
    hist = history()
    mast = mastery(hist, day)
    f = focus(evs)
    items = stream(evs, hist)
    current = items[-1] if items else None
    # Today's work is what the user finished today, whenever it was picked.
    todays = [it for it in items if it["finished"] == day.isoformat()]
    # What a pattern track could still hand out (a track may reuse a skipped problem: it's labeled anyway).
    unavailable = {pk["slug"] for pk in picks(evs)} | queued_today(day)

    firsts = [min(a[0] for a in t if a[1] in SOLVED) for t in hist.values() if any(a[1] in SOLVED for a in t)]
    solved = len(firsts)
    # "Worked" counts re-solves too (most of their recent work redoes old Java solves in Python); the date to the goal
    # counts only problems solved for the first time, over two weeks so one slow day doesn't swing it.
    week = sum(1 for t in hist.values() if any(0 <= (day - a[0]).days < 7 and a[1] not in ("seen", "accepted") for a in t))
    per_day = sum(1 for d in firsts if 0 <= (day - d).days < 14) / 14
    today_n = sum(1 for t in hist.values() if any(a[0] == day and a[1] not in ("seen", "accepted") for a in t))
    eta = (day + dt.timedelta(days=math.ceil((GOAL - solved) / per_day))).isoformat() if per_day >= 1 and solved < GOAL else None

    ready_counts = collections.Counter(readiness(p, hist, mast) for p in cat["problems"]
                                       if p["slug"] not in hist and (f["premium"] or not p["premium"]))
    patterns = []
    for pat in cat["patterns"]:
        probs = [p for p in cat["problems"] if p["pattern"] == pat["id"]]
        m = mast[pat["id"]]
        left = [p for p in probs if p["slug"] not in hist and p["slug"] not in unavailable and (f["premium"] or not p["premium"])]
        patterns.append({**pat, "level": m["level"], "score": m["score"], "tried": m["tried"], "clean": m["clean"],
                         "total": len(probs), "left": len(left),
                         "last": m["last"].isoformat() if m["last"] else None,
                         # How much this pattern shows up in interviews: the summed "asked" of its problems.
                         "weight": round(sum(p["asked"] for p in probs) / 100, 1)})
    patterns.sort(key=lambda p: (CATEGORIES.index(p["category"]) if p["category"] in CATEGORIES else 99, -p["weight"]))

    graded = [it for it in items if it["guess"] and it["state"] == "done"]
    by_cat = collections.defaultdict(lambda: [0, 0])
    for it in graded:
        by_cat[it["reveal"]["category"]][0] += bool(it["reveal"]["right"])
        by_cat[it["reveal"]["category"]][1] += 1
    # The patterns most worth learning next: tier first (core patterns come up in most loops; rare ones barely at
    # new grad), then not started before shaky, then how much the pattern's problems get asked.
    tier = {"core": 0, "common": 1, "rare": 2}
    rank = {"new": 0, "shaky": 1, "untested": 2}
    gaps = sorted((p for p in patterns if p["level"] in rank and p["left"] and p.get("tier") != "rare"),
                  key=lambda p: (tier.get(p.get("tier"), 1), rank[p["level"]], -p["weight"]))[:4]
    try:
        try:
            skip = set(loop_mod().state(day)["slugs"])  # the loop's agains are listed there, not as reviews
        except Exception:
            skip = set()
        due = today_mod().build_queue(day, skip=skip)["due_total"]
    except Exception:
        due = None
    done_today = [it for it in todays if it["state"] == "done"]
    picked_today = sum(1 for it in items if local_date(it["at"]) == day)
    return {
        "date": day.isoformat(), "built": cat["built"],
        "goal": {"target": GOAL, "solved": solved, "week": week, "today": today_n, "per_day": round(per_day, 1), "eta": eta},
        "bank": {"total": len(cat["problems"]), "done": len(hist), "ready": ready_counts["ready"],
                 "stretch": ready_counts["stretch"], "locked": ready_counts["locked"],
                 "premium": sum(p["premium"] for p in cat["problems"])},
        "current": current,
        # Newest first, the current one left out; the page groups them by day.
        "recent": list(reversed(items[:-1]))[:40] if items else [],
        "session": {"done": len(done_today), "picked": picked_today, "skipped": sum(it["state"] == "skipped" for it in todays),
                    "results": dict(collections.Counter(("cold" if it["result"] == "recall" else it["result"]) for it in done_today)),
                    "named": sum(1 for it in done_today if it["guess"]),
                    "named_right": sum(1 for it in done_today if it["guess"] and it["reveal"]["right"])},
        "patterns": patterns, "gaps": [p["id"] for p in gaps],
        "recognition": {"guesses": len(graded), "right": sum(bool(it["reveal"]["right"]) for it in graded),
                        "by_category": {k: {"right": v[0], "total": v[1]} for k, v in by_cat.items()}},
        "categories": CATEGORIES, "companies": companies(), "focus": f, "due_reviews": due,
        "level": level_for(hist, evs, day, write=True), "benchmark": benchmark(hist),
    }


def in_stream(slug, advance=False):
    """Where a LeetCode problem sits in their practice, for Pair: today's number, the item, and what comes next.

    Only the current pick or one picked today counts (an old practice problem reopened weeks later is just a
    problem). With advance=True (Pair just logged it), a done or skipped current problem gets its successor picked,
    so Pair can offer it; otherwise "next" is the current problem, if that's a different one still open."""
    evs = events()
    items = stream(evs)
    if not items:
        return None
    day = dt.date.today()
    mine = [i for i, it in enumerate(items) if it["slug"] == slug and (i == len(items) - 1 or local_date(it["at"]) == day)]
    if not mine:
        return None
    i = mine[-1]
    it, cur = items[i], items[-1]
    nxt = None
    if cur["state"] == "todo" and cur["id"] != it["id"]:
        nxt = cur
    elif advance and cur["id"] == it["id"] and it["state"] != "todo":
        try:
            next_problem(by="pair")
            nxt = stream()[-1]
        except ValueError:  # nothing left with this focus: Pair just doesn't offer a next one
            nxt = None
    # "Problem N today" only for a problem picked today; one carried over from an earlier day has no number.
    number = (sum(1 for x in items[:i + 1] if local_date(x["at"]) == day) if local_date(it["at"]) == day else None)
    return {"index": number, "mode": it["mode"], "item": it, "current": cur["id"] == it["id"],
            "next": {"slug": nxt["slug"], "title": nxt["title"], "url": nxt["url"], "difficulty": nxt["difficulty"]} if nxt else None}


def _current_pick(slug):
    evs = events()
    standing = picks(evs)
    if not standing or standing[-1]["slug"] != slug:
        raise ValueError("that isn't your current practice problem")
    return evs, standing[-1]


def guess(slug, category):
    if category not in CATEGORIES:
        raise ValueError("guess one of the categories")
    with LOCK:
        return _guess(slug, category)


def _guess(slug, category):
    evs, pk = _current_pick(slug)
    if pk.get("mode") == "track":
        raise ValueError("a pattern track is labeled, so there's nothing to guess")
    it = stream(evs)[-1]
    if it["state"] != "todo" or it["seen"]:
        raise ValueError("you've already seen this one's pattern")
    # The first guess is the one that counts: changing it after reading Pair's hints would make the score meaningless.
    if it["guess"]:
        raise ValueError("you already named this one")
    return append({"kind": "guess", "pick": pk["id"], "slug": slug, "guess": category})


def skip(slug, undo=False):
    with LOCK:
        return _skip(slug, undo)


def _skip(slug, undo):
    evs, pk = _current_pick(slug)
    state = stream(evs)[-1]["state"]
    if undo and state != "skipped":
        raise ValueError("it isn't skipped")
    if not undo and state != "todo":
        raise ValueError("it's already done")
    return append({"kind": "unskip" if undo else "skip", "pick": pk["id"], "slug": slug})


def open_slugs():
    """The current problem if it's still open and unlabeled, so Today can leave its label off too."""
    items = stream()
    cur = items[-1] if items else None
    return {cur["slug"]} if cur and cur["state"] == "todo" and cur["mode"] != "track" else set()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="show", choices=["show", "next", "patterns"])
    ap.add_argument("--track")
    ap.add_argument("--company")
    ap.add_argument("--mixed", action="store_true")
    ap.add_argument("--premium", action="store_true", default=None)
    ap.add_argument("--replace", action="store_true", help="put the current open problem back and pick another")
    a = ap.parse_args()
    if a.cmd == "next":
        mode, key = (("track", a.track) if a.track else ("company", a.company) if a.company
                     else ("mixed", None) if a.mixed else (None, None))
        next_problem(mode, key, a.premium, a.replace)
    st = status()
    if a.cmd == "patterns":
        for p in st["patterns"]:
            print(f"{p['category'][:22]:22} {p['name'][:38]:38} {p['level']:7} {p['clean']}/{p['tried']} clean, "
                  f"{p['left']} left, weight {p['weight']}")
        return
    g, se = st["goal"], st["session"]
    print(f"{g['solved']} of {g['target']} solved ({g['today']} today); {g['week']} worked in the last 7 days"
          + (f", on pace for {g['eta']}" if g["eta"] else "") + f". {st['bank']['ready']} problems are ready for you.")
    cur = st["current"]
    if not cur:
        print("Nothing picked yet: practice.py next")
        return
    label = f" ({cur['label']})" if cur.get("label") else ""
    state = {"done": f"done: {cur['result']}", "skipped": "skipped", "todo": "open"}[cur["state"]]
    print(f"\nNow: {cur['title']} [{cur['difficulty']}]{label}, {state}  {cur['url']}")
    if cur["state"] != "todo":
        print("  practice.py next  picks the next one")
    today = [it for it in st["recent"] if local_date(it["at"]) == dt.date.today()]
    if today:
        print(f"\nEarlier today ({se['done']} done):")
        for it in today:
            mark = it["result"] or it["state"]
            print(f"  - {it['title']} [{it['difficulty']}] {mark}: {it['reveal']['pattern']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Reps: short, timed coding drills that make the Python and the building blocks automatic.

NeetCode's account of getting good (research/reps/README.md) is that after enough problems "writing out these
algorithms like DFS, BFS, and binary search was as easy for me as writing a for loop", and union-find or Dijkstra
took under five minutes. Until that's true, Pair's history fills with errors and questions,
mostly Python syntax and the same templates rebuilt from scratch, and that load leaves no room to
think about the problem itself. A rep trains that bottom layer directly instead of hoping a hundred problems do.

A rep is one small function (reps/python/: one Python tool, 1 to 2 minutes; reps/blocks/: one pattern's core
template, 2 to 7 minutes). The first time the user types it along with the reference on screen ("learn"); after that the user
writes it from the blank signature ("recall"), against its tests and a target time. Fast and right pushes it out
on a spaced schedule; slow keeps it close; wrong brings it back tomorrow.

Problems are the main work, reps a warm-up (NeetCode's point: NeetCode got good by doing problems), so:
  - the day's reps fit a budget of about 25 minutes, and what doesn't fit waits for tomorrow;
  - the core (CORE: binary search, two pointers, sliding window, DFS, BFS and the rest NeetCode lists as core
    skills) comes in by itself, one at a time, because NeetCode's later videos are explicit that these come first:
    "get really, really good at just core algorithms, that should be your first target", to under five minutes from
    blank, so that on a Medium the core part is "trivial" and all the thinking goes to applying it. A core rep comes
    back every day until it's under five minutes on two days, then spaces out; slow again, and it's daily again
    ("use it or lose it"). Its variants start only once it's under five: first the circuit, then bending it;
  - any other block is introduced only when a real problem of its pattern beat them (a fail, or a hint with real
    hints, in data/log.tsv), starting down its chain of prerequisites; the user can open any block themselves at any time;
  - a core rep that is the same problem done two ways (islands and components, by DFS and by BFS) has a twin
    (reps/blocks/<id>.py with `twin of:`): its own rep and clock, in as soon as the first is learned, then right
    after it whenever both are due, so the two are done side by side; after the twin, the first version shows under
    its reference with what changes marked;
  - a block's recalls rotate through the base and its variants (reps/blocks/<id>--<variant>.py: the same idea bent
    the way an interviewer bends it), because a template recited one way breaks on the modified version interviews
    ask (NeetCode's warning, and the evidence on varied practice);
  - a Python rep comes due when Pair's journal shows them reaching for that tool (its `signals:`);
  - the target adapts to their own pace once there's enough data, within limits, and the number of new reps a day
    follows how many the user actually does.
Each of these is listed in build()["adaptations"] with its reason, for the page and for /prep.

State is data/reps.jsonl, one line per finished rep: {at, deck, id, variant, mode, ok, seconds, wall, runs, errors,
fast}. Results of problems stay in data/log.tsv; this file never writes there.

Usage: reps.py              today's reps
       reps.py list         every rep with its state
"""
import argparse
import ast
import collections
import datetime as dt
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class _Files:
    """scripts/reps_files.py, loaded by path and reloaded when it changes. The Mock Room reloads this file (reps.py)
    whenever it changes; a plain import would keep the first reps_files it ever loaded, and a reps.py that expects
    newer fields would then fail on an old parser."""
    _mtime, _mod = None, None

    def __getattr__(self, name):
        import importlib.util
        path = Path(__file__).resolve().parent / "reps_files.py"
        m = path.stat().st_mtime
        if _Files._mtime != m:
            spec = importlib.util.spec_from_file_location("reps_files_live", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _Files._mtime, _Files._mod = m, mod
        return getattr(_Files._mod, name)


reps_files = _Files()

# REPS_DIR lets a test run against a copy of the decks: the coach (mockroom/coach.py) writes new reps there.
REPS_ROOT = Path(os.environ.get("REPS_DIR") or ROOT / "reps")
DECKS = {"python": REPS_ROOT / "python", "blocks": REPS_ROOT / "blocks"}
DECK_ORDER = ["python", "blocks"]
# The code items of one-off sets (reps/sets/<id>/, scripts/sets.py) load as the "drill" deck: whole problems, done in
# the set's order, against their tests. Never scheduled, so they leave their reps' boxes, paces and caps alone; when
# the set is removed, they're gone from the page.
UNSCHEDULED = {"drill"}


def _sets():
    """scripts/sets.py, loaded by path and reloaded when it changes (as reps_files)."""
    import importlib.util
    path = Path(__file__).resolve().parent / "sets.py"
    m = path.stat().st_mtime
    if _sets.cache and _sets.cache[0] == m:
        return _sets.cache[1]
    spec = importlib.util.spec_from_file_location("sets_live", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _sets.cache = (m, mod)
    return mod


_sets.cache = None
HARNESS = ROOT / "mockroom" / "judge_harness.py"

# Same rule as practice.py: a server running the stand-in Claude (tests) never touches their real file.
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))
STATE = Path(os.environ.get("REPS_STATE") or (Path(tempfile.gettempdir()) / f"reps-test-{os.getpid()}.jsonl"
                                              if _TEST else ROOT / "data" / "reps.jsonl"))
LOCK = threading.RLock()

# Days until the next recall, by box. A fast, right recall moves a rep up one box; box 2 and above is "fluent".
INTERVALS = [1, 3, 7, 16, 35, 75]
FLUENT_BOX = 2
# New reps a day, before adapting to what the user actually does (adapt_caps). Python reps are a minute each; a new block
# only ever comes from a real problem that tripped them.
NEW_PER_DAY = {"python": 6, "blocks": 2}
CAP_RANGE = {"python": (3, 10), "blocks": (1, 3)}
# The day's reps stop at about this many minutes of targets (a type-along counts 1.6 times): a warm-up, not the day.
# 25 since the core came in (it was 15): a core rep takes up to five minutes, and three can be on the go at once.
BUDGET_MINUTES = 25
# The core: the algorithms NeetCode says to make automatic before anything else ("binary search, DFS, BFS, sliding
# window and a bunch of other core algorithms"; neetcode.io's Core Skills adds matrix DFS and BFS, the adjacency
# list, topological sort, union-find, Dijkstra), in the order they come in. Prerequisites (needs:) still apply.
CORE = ["binary-search", "two-pointers", "sliding-window", "stack-match", "reverse-list", "tree-depth", "level-order",
        "grid-dfs", "graph-build", "grid-bfs", "topo-sort", "heap-top-k", "subsets", "union-find", "dp-1d", "dijkstra"]
CORE_BAR = 300         # NeetCode's bar: "eventually you should get to a point where you can implement this in less
                       # than 5 minutes". From the blank signature, every test passing, active time.
CORE_MEET_DAYS = 2     # under the bar on this many days in a row (the day's first recall each time) and it's made
CORE_BUILDING_MAX = 3  # at most this many core reps on the go (learned, not yet made) before a new one starts
CORE_NEW_PER_DAY = 1
# Their pace, once the user has done this many passed recalls in a deck: that deck's targets stretch by their median ratio,
# but never past PACE_MAX.
PACE_MIN_RECALLS, PACE_MAX = 6, 1.5
READ_SECONDS = 20  # every target also allows this long to read the task
GRACE = 1.15  # "fast" allows this much over the target: 1:35 on a 1:30 target isn't a different skill
SIGNAL_DAYS = 14  # how far back Pair's journal can pull a Python rep forward
# How long a real problem's hint or fail keeps pulling its blocks forward.
ROUTE_DAYS = 30
DECK_NAMES = {"python": "Python", "blocks": "Building blocks", "drill": "Drill"}

_cache = {"key": None, "data": None}


# ---------- the reps themselves ----------

def catalog():
    """{"reps": [rep, ...] in deck then order, "by_id": {...}, "broken": [(file, why)]}, reloaded when a file changes.

    A rep file that doesn't parse is listed as broken instead of taking the page down."""
    files = sorted(p for d in DECKS.values() if d.exists() for p in d.glob("*.py"))
    parser = Path(__file__).resolve().parent / "reps_files.py"
    try:
        sets = _sets()
        set_files, set_key = sets.code_files(), sets.watch_key()
    except Exception as e:  # a broken sets.py must not take the reps down with it
        set_files, set_key = [], ("sets.py failed", repr(e))
    def mtime(p):
        try:
            return p.stat().st_mtime
        except OSError:  # removed since the listing (the coach takes back a rep it wrote): the next call relists
            return None

    key = (tuple((str(p), mtime(p)) for p in files + [parser]), set_key)
    if _cache["key"] == key:
        return _cache["data"]
    reps, broken = [], []
    for deck, d in DECKS.items():
        for p in sorted(d.glob("*.py")) if d.exists() else []:
            try:
                r = reps_files.load(p)
            except (reps_files.RepError, SyntaxError, OSError, ValueError) as e:
                broken.append((str(p.relative_to(ROOT)), str(e)))
                continue
            r["deck"] = deck
            reps.append(r)
    for sid, pos, p in set_files:
        try:
            r = reps_files.load(p)
        except (reps_files.RepError, SyntaxError, OSError, ValueError) as e:
            broken.append((str(p.relative_to(ROOT)) if ROOT in p.parents else str(p), str(e)))
            continue
        # The set's order, not the file's: set.md is where the order is decided.
        r.update(deck="drill", set=sid, order=pos)
        reps.append(r)
    # Variants hang off their base: one schedule, several faces. They're in by_id (a card and a check can name one)
    # but not in "reps", which is what gets scheduled and listed.
    bases = {r["id"]: r for r in reps if not r["variant_of"]}
    for r in bases.values():
        r["variants"] = []
    for r in reps:
        if r["variant_of"]:
            if r["variant_of"] in bases:
                bases[r["variant_of"]]["variants"].append(r)
            else:
                broken.append((f"reps/{r['deck']}/{r['id']}.py", f"a variant of {r['variant_of']!r}, which isn't here"))
    for r in bases.values():
        r["variants"].sort(key=lambda v: v["id"])
    # Twins hang off the rep they twin but keep their own schedule; a twin of a variant, of a twin or of nothing
    # here is broken, and isn't scheduled.
    for r in bases.values():
        r["twins"] = []
    for r in list(bases.values()):
        if not r["twin_of"]:
            continue
        other = bases.get(r["twin_of"])
        if other and not other["twin_of"]:
            other["twins"].append(r)
        else:
            broken.append((f"reps/{r['deck']}/{r['id']}.py", f"a twin of {r['twin_of']!r}, which isn't a rep here"))
            del bases[r["id"]]
    for r in bases.values():
        r["twins"].sort(key=lambda t: (t["order"], t["id"]))
    by_id = {r["id"]: r for r in reps if (not r["variant_of"] or r["variant_of"] in bases)
             and (r["variant_of"] or r["id"] in bases)}
    drill = sorted((r for r in bases.values() if r["deck"] in UNSCHEDULED), key=lambda r: (r["set"], r["order"]))
    reps = sorted((r for r in bases.values() if r["deck"] not in UNSCHEDULED),
                  key=lambda r: (DECK_ORDER.index(r["deck"]), r["order"], r["id"]))
    core = [x for rid in CORE if rid in bases for x in [rid] + [t["id"] for t in bases[rid]["twins"]]]
    data = {"reps": reps, "by_id": by_id, "broken": broken, "core": core, "drill": drill}
    _cache.update(key=key, data=data)
    return data


def is_core(rep):
    """A core rep, a variant of one (a variant shares its base's bar), or a twin of one (the same problem done the
    other way: the same bar)."""
    return (rep.get("variant_of") or rep.get("id")) in CORE or rep.get("twin_of") in CORE


def core_ids():
    """The core reps in the order they're shown: CORE, each followed by its twins."""
    return catalog()["core"]


def reference_code(rep):
    """The solution as the user should see it: the task section without its tests."""
    _, task = reps_files.split(rep["src"])
    lines = task.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("if __name__"):
            lines = lines[:i]
            break
    return "\n".join(lines).strip("\n") + "\n"


def imports(rep):
    """The import lines above the given/task sections, so the reference the user reads shows them too."""
    return reps_files.imports(rep["src"])


# ---------- state ----------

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
        if isinstance(e, dict) and e.get("kind") == "rep":
            out.append(e)
    return out


def local_date(stamp):
    try:
        return dt.datetime.fromisoformat(stamp).date()
    except (TypeError, ValueError):
        return dt.date.min


def append(ev):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with STATE.open("a") as f:
        f.write(json.dumps(ev) + "\n")


def rep_state(evs, core=None):
    """One rep's state from its events, oldest first: {box, due, learned, last, best, tries, ...}.

    box is None until the user has typed it once (learned). For a core rep (core=None works it out from the events' id),
    under_streak counts the recalls in a row, each the first real one of its day, that passed in under CORE_BAR;
    met_on is the day that first reached CORE_MEET_DAYS. Until it's there (again), the rep is due every day."""
    if core is None:
        core = bool(evs) and evs[0].get("id") in core_ids()
    st = {"box": None, "due": None, "learned": None, "last": None, "best": None, "tries": 0, "last_ok": None,
          "last_seconds": None, "under_streak": 0, "met_on": None}
    for e in evs:
        day = local_date(e.get("at"))
        st["tries"] += 1
        st["last"] = day
        st["last_ok"] = bool(e.get("ok"))
        st["last_seconds"] = e.get("seconds")
        if e.get("mode") == "learn":
            if e.get("ok"):
                st["learned"] = st["learned"] or day
                if st["box"] is None:
                    st["box"] = 0
                # Typing it along again (after a miss, say) proves only that the user can copy it: it comes back tomorrow
                # from memory. It doesn't move the box: a miss before it already did, as much as a miss should.
                st["due"] = day + dt.timedelta(days=INTERVALS[0])
                if core:
                    st["under_streak"] = 0  # typed along again: the next recalls have to show it from scratch
            continue
        if st["box"] is None:  # a recall before any learn (the user skipped the type-along): it counts as learning it
            st["box"], st["learned"] = 0, day
        early = st["due"] is not None and day < st["due"]
        slow_before, st["slow_run"] = st.get("slow_run"), False
        if not e.get("ok") and early:
            # Extra practice before it was due that didn't come together: one box down and back tomorrow, not the
            # whole ladder (doing more should never cost more than it shows).
            st["box"] = max(0, st["box"] - 1)
            st["due"] = min(st["due"], day + dt.timedelta(days=1))
        elif not e.get("ok"):
            st["box"] = 0
            st["due"] = day + dt.timedelta(days=1)
        elif early:
            # Right, but before it was due (again the same day, say): that's short-term memory talking, so it moves
            # nothing. Only a recall after the gap shows it stuck.
            st["slow_run"] = slow_before
        elif e.get("fast"):
            st["box"] = min(st["box"] + 1, len(INTERVALS) - 1)
            st["due"] = day + dt.timedelta(days=INTERVALS[st["box"]])
        else:
            # Right but slow: it isn't automatic yet. It comes back sooner than its box would say (never as soon as
            # a miss), and a rep that has gone slow drops a box. Right twice in a row at the bottom, even slowly, and
            # it moves up anyway: the user knows it, and a rep the user's always a bit slow on shouldn't come back every two days
            # forever.
            if st["box"] >= FLUENT_BOX:
                st["box"] -= 1
            elif st["box"] == 0 and slow_before:
                st["box"] = 1
            st["slow_run"] = st["box"] == 0
            st["due"] = day + dt.timedelta(days=max(2, INTERVALS[st["box"]] // 2))
        if core and not early:
            # Extra practice before it was due moves nothing here either: only a day's real recall is a verdict.
            under = bool(e.get("ok")) and isinstance(e.get("seconds"), (int, float)) and e["seconds"] <= CORE_BAR
            st["under_streak"] = st["under_streak"] + 1 if under else 0
            if st["under_streak"] >= CORE_MEET_DAYS and st["met_on"] is None:
                st["met_on"] = day
        if core and st["under_streak"] < CORE_MEET_DAYS:
            st["due"] = min(st["due"], day + dt.timedelta(days=1))
        if e.get("ok") and isinstance(e.get("seconds"), (int, float)):
            st["best"] = e["seconds"] if st["best"] is None else min(st["best"], e["seconds"])
    return st


def early_ats(evs):
    """(rep id, "at" stamp) of each recall done before it was due (extra practice): they move nothing, and nothing
    should count them as progress. Keyed by the rep too: two reps can finish in the same second."""
    by_rep = collections.defaultdict(list)
    for e in sorted(evs, key=lambda e: e.get("at") or ""):
        by_rep[e.get("id")].append(e)
    out, core = set(), set(core_ids())
    for rid, es in by_rep.items():
        for i, e in enumerate(es):
            if e.get("mode") != "recall":
                continue
            st = rep_state(es[:i], core=rid in core)
            if st["due"] is not None and local_date(e.get("at")) < st["due"]:
                out.add((e.get("id"), e.get("at")))
    return out


def level(st):
    if st["box"] is None:
        return "new"
    return "fluent" if st["box"] >= FLUENT_BOX else "learning"


def core_status(st):
    """Where a core rep stands against NeetCode's bar: new, building (learned, not yet under it on CORE_MEET_DAYS
    days in a row), under (made), or slipping (made once, then a miss or a slow day: daily again until it's back)."""
    if st["box"] is None:
        return "new"
    if st["under_streak"] >= CORE_MEET_DAYS:
        return "under"
    return "slipping" if st["met_on"] else "building"


# ---------- what their real problems say ----------

_practice = {"mtime": None, "mod": None}


def practice_mod():
    """scripts/practice.py (the bank: each problem's pattern), loaded by path and reloaded when it changes, the way
    practice.py loads today.py, so a long-running server never routes with an old copy."""
    import importlib.util
    path = Path(__file__).resolve().parent / "practice.py"
    m = path.stat().st_mtime
    if _practice["mtime"] != m:
        spec = importlib.util.spec_from_file_location("reps_practice", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _practice.update(mtime=m, mod=mod)
    return _practice["mod"]


_lessons = {"mtime": None, "mod": None}


def lessons_mod():
    """scripts/lessons.py (what the room changed after their rounds), loaded by path and reloaded when it changes."""
    import importlib.util
    path = Path(__file__).resolve().parent / "lessons.py"
    m = path.stat().st_mtime
    if _lessons["mtime"] != m:
        spec = importlib.util.spec_from_file_location("reps_lessons", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _lessons.update(mtime=m, mod=mod)
    return _lessons["mod"]


def round_pulls(day, by_rep):
    """rep id -> why (as pulled() gives it) for the reps a scored round asked for that the user hasn't done since the
    round. By the moment, not the date: a rep done that morning doesn't answer a round that afternoon."""
    try:
        lm = lessons_mod()
        asked = lm.rep_pulls(day)
    except Exception as e:  # a half-written lessons file: reps still work, just without what the rounds asked
        print(f"reps: lessons: {e!r}", file=sys.stderr)
        return {}
    out = {}
    for rid, (when, label, why, round_id) in asked.items():
        done = [t for t in (lm.parse_at(e.get("at")) for e in by_rep.get(rid, [])) if t]
        if not done or max(done) < when:
            out[rid] = (when.date(), label, None, why or "the round called for it", 1, round_id)
    return out


def tripped(row):
    """Did the pattern itself beat them? today.tripped: a fail, or a hint result with at least one real hint (Pair logs
    "hint" for syntax questions alone too, "0 hints, 3 questions"; that's the Python deck's job, not a block's)."""
    return practice_mod().today_mod().tripped(row)


def struggles(day):
    """pattern id -> (date, problem title, times): the latest problem of that pattern that beat them in the last
    ROUTE_DAYS days, and how many times one did."""
    try:
        practice = practice_mod()
        cat = practice.catalog()
        by_log = {practice.log_slug(p): p for p in cat["problems"]}
        rows = practice.today_mod().attempts(practice.today_mod().load_log())
    except Exception:  # no bank, a half-edited file: reps still work, just without routing
        return {}
    out = {}
    for a in rows:
        p = by_log.get(a.get("slug"))
        if not p or not tripped(a):
            continue
        when = local_date(a.get("date") + "T12:00") if a.get("date") else dt.date.min
        if 0 <= (day - when).days <= ROUTE_DAYS:
            n = out[p["pattern"]][2] + 1 if p["pattern"] in out else 1
            if p["pattern"] not in out or out[p["pattern"]][0] <= when:
                out[p["pattern"]] = (when, p["title"], n)
            else:
                out[p["pattern"]] = out[p["pattern"]][:2] + (n,)
    return out


def _route(rep, st, hurt):
    """(date, problem title) of the real problem that pulled this block forward, if one did since the user last did it."""
    hits = [hurt[p] for p in rep["patterns"] if p in hurt]
    if not hits:
        return None
    when, title, _ = max(hits)
    times = sum(h[2] for h in hits)
    return (when, title, times) if (st["last"] is None or st["last"] < when) else None


# ---------- what Pair's journal says ----------

PAIR_JOURNAL = Path(os.environ.get("PAIR_JOURNAL") or ROOT / "data" / "pair.jsonl")


def pair_signals(day):
    """Python rep id -> (date, a short quote): the latest time in SIGNAL_DAYS that Pair's journal shows them reaching
    for that rep's tool, by its `signals:` pattern (a regular expression in the rep file)."""
    cat = catalog()
    pats = [(r, re.compile(r["signals"], re.I)) for r in cat["reps"] if r["deck"] == "python" and r["signals"]]
    if not pats:
        return {}
    try:
        lines = PAIR_JOURNAL.read_text().splitlines()
    except OSError:
        return {}
    out = {}
    for line in lines:
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("kind") not in ("ask", "error", "wrong"):
            continue
        when = local_date(e.get("at"))
        if not 0 <= (day - when).days <= SIGNAL_DAYS:
            continue
        # Their question and Pair's one-line takeaway; for an error, the first lines of Pair's explanation. Not the
        # whole answer: its code samples mention range(), stack[-1] and the rest everywhere, which says nothing.
        parts = [e.get("question") or "", e.get("takeaway") or ""]
        if e.get("kind") in ("error", "wrong"):
            parts.append(" ".join((e.get("answer") or "").split("\n")[:2])[:300])
        text = " ".join(parts)
        for r, rx in pats:
            if rx.search(text) and (r["id"] not in out or out[r["id"]][0] <= when):
                said = e.get("question") if e.get("kind") == "ask" and e.get("question") else (
                    e.get("takeaway") or e.get("answer") or "")
                title = re.sub(r"^\d+\.\s*", "", e.get("title") or e.get("slug") or "")
                who = "you asked Pair" if e.get("kind") == "ask" else "Pair explained an error"
                out[r["id"]] = (when, title, f"{who}: {first_sentence(said)}")
    return out


def first_sentence(text, limit=140):
    """The first sentence of a journal entry, for a short quote."""
    t = " ".join((text or "").split())
    parts = re.findall(r".+?[.?!](?=\s|$)", t) or [t]
    out = parts[0]
    # "The error is on `x`." alone says where, not what: take the next sentence with it.
    if len(out) < 60 and len(parts) > 1:
        out += " " + parts[1].strip()
    return out if len(out) <= limit else out[:limit - 1].rsplit(" ", 1)[0] + "…"


# ---------- adapting to them ----------

def pace_factor(evs, cat, deck=None):
    """How much their passed recalls take next to their targets, per deck (a minute-long Python rep and a six-minute
    block don't scale the same): the median ratio, from 1 (on target) to PACE_MAX, once there are PACE_MIN_RECALLS
    of them; 1 before that. Typing speed and an editor with Vim keys differ from person to person, and "slow" should
    mean "not automatic yet", not "types slower than the author guessed". With no deck: {deck: (factor, n)}."""
    if deck is None:
        return {d: pace_factor(evs, cat, d) for d in DECK_ORDER}
    if deck in UNSCHEDULED:
        return 1.0, 0  # a drill's clock is the same for everyone: the round's, not their pace
    ratios = []
    early = early_ats(evs)
    for e in evs:
        if (e.get("id"), e.get("at")) in early:
            continue  # a same-day redo of a rep just learned is short-term memory, not their pace
        r = cat["by_id"].get(e.get("variant") or e.get("id"))
        if r and is_core(r):
            continue  # a core rep's bar is NeetCode's five minutes for everyone; it says nothing about the targets
        if (r and r["deck"] == deck and e.get("mode") == "recall" and e.get("ok")
                and isinstance(e.get("seconds"), (int, float))):
            ratios.append(e["seconds"] / (r["minutes"] * 60 + READ_SECONDS))
    if len(ratios) < PACE_MIN_RECALLS:
        return 1.0, len(ratios)
    ratios.sort()
    mid = ratios[len(ratios) // 2]
    return round(min(PACE_MAX, max(1.0, mid)), 2), len(ratios)


def adapt_caps(evs, day):
    """New reps a day, from what the user actually does on their last two days of reps (each day's queue is recorded with its
    first rep, as "queued"). Both days finished, most recalls fast: more new ones. Both days under half done: fewer.
    Returns ({deck: cap}, reason or None)."""
    caps = dict(NEW_PER_DAY)
    days = sorted({local_date(e.get("at")) for e in evs if local_date(e.get("at")) < day})[-2:]
    if len(days) < 2:
        return caps, None
    stats = []
    for d in days:
        dn = [e for e in evs if local_date(e.get("at")) == d]
        queued = max((e.get("queued") or 0) for e in dn)
        if not queued:
            return caps, None
        stats.append((len({e.get("id") for e in dn}), queued, dn))
    early = early_ats(evs)
    recalls = [e for _, _, dn in stats for e in dn if e.get("mode") == "recall" and (e.get("id"), e.get("at")) not in early]
    fast = not recalls or sum(1 for e in recalls if e.get("fast")) >= 0.6 * len(recalls)
    lo, hi = CAP_RANGE["python"]
    if all(done >= q for done, q, _ in stats) and fast:
        caps["python"] = min(hi, caps["python"] + 2)
        caps["blocks"] = min(CAP_RANGE["blocks"][1], caps["blocks"] + 1)
        return caps, "You finished all your reps on your last 2 days, mostly on time."
    if all(done < q / 2 for done, q, _ in stats):
        caps["python"] = max(lo, caps["python"] - 2)
        caps["blocks"] = max(CAP_RANGE["blocks"][0], caps["blocks"] - 1)
        return caps, "You did under half your reps on your last 2 days."
    return caps, None


def target_seconds(rep, pace):
    """The target for one rep, in seconds: its minutes plus time to read the task, stretched by their pace. A core rep's
    target is NeetCode's bar, the same for everyone and never stretched."""
    if is_core(rep):
        return CORE_BAR
    return round((rep["minutes"] * 60 + READ_SECONDS) * pace)


# ---------- today ----------

def build(day=None, evs=None):
    """Everything the page and the CLI show: today's queue, what waits for tomorrow, every rep's state, and what
    adapted to them and why."""
    day = day or dt.date.today()
    cat = catalog()
    evs = events() if evs is None else evs
    by_rep = collections.defaultdict(list)
    for e in evs:
        by_rep[e.get("id")].append(e)
    hurt = struggles(day)
    signals = pair_signals(day)
    taught = round_pulls(day, by_rep)
    paces = pace_factor(evs, cat)
    states = {r["id"]: rep_state(by_rep[r["id"]], core=is_core(r)) for r in cat["reps"]}
    today_evs = [e for e in evs if local_date(e.get("at")) == day and e.get("id") in states]
    # A core twin is outside the deck's room for new reps (it's one algorithm two ways), so it isn't counted here.
    learned_today = collections.Counter(cat["by_id"][rid]["deck"] for rid in {e["id"] for e in today_evs}
                                        if states[rid]["learned"] == day
                                        and not (cat["by_id"][rid]["twin_of"] and is_core(cat["by_id"][rid])))
    done_today = {e["id"] for e in today_evs}
    adaptations = []

    def pulled(r, st):
        """Why a real signal pulls this rep forward today, if one does since the user last did it: (date, what, toward,
        quote, times[, round id]). A round that asked for it wins a tie: it's the most direct reason there is."""
        hit = None
        if r["deck"] == "blocks":
            h = _route(r, st, hurt)
            hit = (h[0], h[1], None, None, h[2]) if h else None
        else:
            sig = signals.get(r["id"])
            if sig and (st["last"] is None or st["last"] < sig[0]):
                hit = (sig[0], sig[1], None, sig[2], 1)
        lesson = taught.get(r["id"])
        if lesson and (not hit or lesson[0] >= hit[0]):
            return lesson
        return hit

    due, fresh = [], []
    for r in cat["reps"]:
        st = states[r["id"]]
        why = pulled(r, st)
        if st["box"] is not None:
            if (st["due"] and st["due"] <= day) or why:
                due.append((r, "recall", why))
        elif r["id"] not in done_today:
            fresh.append((r, why))

    def needs_met(r):
        return all(states.get(n, {"box": 0})["box"] is not None or n not in cat["by_id"] for n in r["needs"])

    # The core comes in by itself, in CORE's order, one a day, while fewer than CORE_BUILDING_MAX are on the go.
    building = [rid for rid in CORE if rid in states and core_status(states[rid]) in ("building", "slipping")]
    core_today = sum(1 for rid in CORE if rid in states and states[rid]["learned"] == day)
    core_room = 0 if len(building) >= CORE_BUILDING_MAX else max(0, CORE_NEW_PER_DAY - core_today)

    # A routed block the user can't start yet (its prerequisites aren't learned) passes its pull to the first unlearned
    # prerequisite down the chain, so a failed Course Schedule starts the road to topological sort today.
    routed_new = {r["id"]: why for r, why in fresh if why}
    for rid, why in list(routed_new.items()):
        cur, seen = cat["by_id"][rid], set()
        while not needs_met(cur) and cur["id"] not in seen:
            seen.add(cur["id"])
            cur = next(cat["by_id"][n] for n in cur["needs"] if n in cat["by_id"] and states[n]["box"] is None)
        if cur["id"] != rid and states[cur["id"]]["box"] is None:
            old = routed_new.get(cur["id"])
            mine = (why[0], why[1], cat["by_id"][rid]["title"], None, why[4], *why[5:])
            # Its own pull (or one already passed down) wins a tie: it's the more direct reason.
            if not old or mine[0] > old[0]:
                routed_new[cur["id"]] = mine
    fresh = [(r, routed_new.get(r["id"])) for r, _ in fresh]

    caps, cap_why = adapt_caps(evs, day)
    if cap_why:
        adaptations.append({"what": f"{caps['python']} new Python reps a day, not {NEW_PER_DAY['python']}",
                            "why": cap_why})

    plan = next((e.get("plan") for e in sorted(today_evs, key=lambda e: e.get("at") or "") if e.get("plan")), None) or []
    new = []
    for deck in DECK_ORDER:
        room = caps[deck] - learned_today[deck]
        cands = [(r, why) for r, why in fresh if r["deck"] == deck and needs_met(r)]
        # Promised this morning (in the plan the day's first rep recorded), still new and not done: it goes first.
        promised = [(r, why) for r, why in fresh if r["deck"] == deck and r["id"] in plan and (r, why) not in cands]
        cands = promised + cands
        core_next, twins_next = [], []
        if deck == "blocks":
            # A core twin comes in as soon as the rep it twins is learned, whatever the core lane's room: the two are
            # one algorithm done two ways, so it isn't another one on the go.
            twins_next = [(r, why) for r, why in cands
                          if r["twin_of"] and is_core(r) and states[r["twin_of"]]["box"] is not None]
            cands = [(r, why) for r, why in cands if not (r["twin_of"] and is_core(r))]
            # The next core rep (it comes in by itself), and otherwise only what their problems pulled in: problems are
            # the main work, a block supports them.
            # A core rep this morning's plan promised goes first in the core lane (not the deck's room, which other
            # blocks may have used up since); then the rest in CORE's order.
            core_next = sorted(((r, why) for r, why in cands if not why and r["id"] in CORE),
                               key=lambda x: (x[0]["id"] not in plan, CORE.index(x[0]["id"])))
            cands = [(r, why) for r, why in cands if why or (r["id"] in plan and r["id"] not in CORE)]
        # What a real signal pulled in goes first: the pattern that beat them most often, then the one that has
        # waited longest (so an old struggle isn't starved by new ones before it expires); then the roadmap's order.
        # A round's ask goes before the log's: it names the exact moment, and it's the newest evidence there is.
        cands.sort(key=lambda x: (x[0]["id"] not in plan, x[1] is None, not (x[1] and len(x[1]) > 5), -(x[1][4] if x[1] else 0),
                                  x[1][0].toordinal() if x[1] else 0, x[0]["order"]))
        taken_now = cands[:max(0, room)]
        new += [(r, "learn", why) for r, why in taken_now]
        # A core rep a problem pulled in (or the plan promised) is the day's core rep: the lane's room is per day.
        room_left = core_room - sum(1 for r, _ in taken_now if r["id"] in CORE)
        if core_next and core_next[0][0]["id"] in plan:
            # Promised: it keeps its place even if three are on the go now; only the one-a-day rule applies.
            room_left = max(room_left, CORE_NEW_PER_DAY - core_today - sum(1 for r, _ in taken_now if r["id"] in CORE))
        new += [(r, "learn", None) for r, _ in core_next[:max(0, room_left)]]
        new += [(r, "learn", why) for r, why in twins_next]

    def overdue(x):
        st = states[x[0]["id"]]
        return (day - st["due"]).days if st["due"] else 0

    due.sort(key=lambda x: (x[2] is None, DECK_ORDER.index(x[0]["deck"]), -overdue(x), x[0]["order"]))
    # Order: recalls their real work pulled forward, then everything due (spaced reviews are what keeps a rep, so they
    # never wait behind new ones), then new reps their work pulled in (blocks a problem tripped on first), then the rest.
    def rank(x):
        r, mode, why = x
        if mode == "recall":
            return (0 if why else 1, DECK_ORDER.index(r["deck"]))
        return (2 if why or is_core(r) else 3, 0 if r["deck"] == "blocks" else 1)
    ordered = pair_twins(sorted(due + new, key=rank))
    items = [item(r, states[r["id"]], mode, why, day, paces[r["deck"]][0]) for r, mode, why in ordered]
    # The budget: pulled-in reps first, then due ones (Python first, it's short), then new, until about
    # BUDGET_MINUTES. What doesn't fit stays due and comes first tomorrow, or now if the user asks for more.
    # The budget is for the day: what the user has already done today counts against it.
    used = sum(cat["by_id"][rid]["minutes"] * (1.6 if any(e.get("mode") == "learn" and e["id"] == rid for e in today_evs) else 1.0)
               for rid in done_today)
    queue, later, placed = [], [], {}
    for q in items:
        cost = q["minutes"] * (1.6 if q["mode"] == "learn" else 1.0)
        fits = used + cost <= BUDGET_MINUTES + 0.5 or (not queue and used < BUDGET_MINUTES / 2)
        if q.get("twin_of") in placed and q["mode"] == "recall":
            fits = placed[q["twin_of"]]  # a due twin goes where the rep it twins went: the two are done together
        placed[q["id"]] = fits
        if fits:
            queue.append(q)
            used += cost
        else:
            later.append(q)

    for q in queue + later:
        # A twin's reason is its twin, even when a problem of its pattern also pulled it: that's why it's here now.
        if q.get("core") and q.get("mode") == "learn" and q.get("twin_of"):
            other = cat["by_id"][q["twin_of"]]["title"]
            adaptations.append({"what": q["title"], "why": f"Same problem as {other}, done the other way. Comes right after it."})
        elif q.get("core") and q.get("mode") == "learn" and not q.get("routed"):
            adaptations.append({"what": q["title"], "why":
                                f"One of the {len(CORE)} core algorithms. Daily until it's under {fmt_secs(CORE_BAR)} "
                                f"on {CORE_MEET_DAYS} days in a row."})
        elif q.get("routed"):
            w = q["routed"]
            why = (f"From {w['problem']} ({shortday(w['date'])}): {w['quote']}" if w.get("source") == "round" and w.get("quote")
                   else f"On {w['problem']} ({shortday(w['date'])}), {w['quote']}" if w.get("quote")
                   else f"You failed or needed hints on {w['problem']} ({shortday(w['date'])}).")
            if why[-1] not in ".?!…":
                why += "."
            adaptations.append({"what": q["title"], "why": why + (f" A step toward {w['toward']}." if w.get("toward") else "")})
    for deck, (pace, pace_n) in paces.items():
        if pace > 1.0:
            adaptations.append({"what": f"{DECK_NAMES[deck]} goals ×{pace}, to match your pace", "why":
                                f"Your {pace_n} passes from memory took a median of {pace}× the goal. Capped at ×{PACE_MAX}."})

    decks = {}
    for deck in DECK_ORDER:
        rows = [item(r, states[r["id"]], None, None, day, paces[deck][0]) for r in cat["reps"] if r["deck"] == deck]
        decks[deck] = {"name": DECK_NAMES[deck], "reps": rows,
                       "counts": dict(collections.Counter(x["level"] for x in rows))}
    done = []
    early_set = early_ats(evs)
    for e in sorted(today_evs, key=lambda e: e.get("at") or ""):
        r = cat["by_id"][e["id"]]
        v = cat["by_id"].get(e.get("variant") or "") or r
        # Was it due when the user did it? A recall before then is extra practice: fine, but it moves nothing, and the
        # page should say so rather than show it as progress.
        early = (e.get("id"), e.get("at")) in early_set
        done.append({"id": r["id"], "deck": r["deck"], "title": v["title"], "mode": e.get("mode"),
                     "ok": bool(e.get("ok")), "fast": bool(e.get("fast")), "seconds": e.get("seconds"),
                     "target": e.get("target") or target_seconds(v, paces[r["deck"]][0]), "variant": e.get("variant"),
                     "early": early, "at": e.get("at")})
    core_rows = []
    early_all = early_ats(evs)
    for rid in cat["core"]:
        r = cat["by_id"].get(rid)
        if not r or r.get("variant_of"):
            continue
        st = states[rid]
        times = [{"date": local_date(e.get("at")).isoformat(), "seconds": e.get("seconds"), "ok": bool(e.get("ok")),
                  "mode": e.get("mode"), "early": (e.get("id"), e.get("at")) in early_all, "variant": e.get("variant")}
                 for e in sorted(by_rep[rid], key=lambda e: e.get("at") or "")]
        core_rows.append({"id": rid, "title": r["title"], "status": core_status(st), "times": times,
                          "best": st["best"], "due": st["due"].isoformat() if st["due"] else None,
                          "under_streak": st["under_streak"], "met_on": st["met_on"].isoformat() if st["met_on"] else None,
                          "minutes": r["minutes"], "problem": r["problem"], "variants": len(r.get("variants") or []),
                          "twin_of": r["twin_of"] or None})
    counts = collections.Counter(x["status"] for x in core_rows)
    core = {"bar": CORE_BAR, "meet": CORE_MEET_DAYS, "rows": core_rows, "total": len(core_rows), "algorithms": len(CORE),
            "under": counts["under"], "building": counts["building"] + counts["slipping"], "new": counts["new"]}
    return {"date": day.isoformat(), "queue": queue, "later": later, "budget": BUDGET_MINUTES, "core": core,
            "drill": drill_rows(cat, by_rep, day),
            "minutes": round(sum(q["minutes"] * (1.6 if q["mode"] == "learn" else 1.0) for q in queue)),
            "done": done, "decks": decks, "streak": streak(evs, day), "broken": cat["broken"],
            "pace": {d: {"factor": p, "recalls": n} for d, (p, n) in paces.items()},
            "caps": caps, "adaptations": adaptations,
            "struggles": {k: {"date": v[0].isoformat(), "problem": v[1], "times": v[2]} for k, v in sorted(hurt.items())},
            "signals": {k: {"date": v[0].isoformat(), "problem": v[1], "quote": v[2]} for k, v in sorted(signals.items())}}


def drill_rows(cat, by_rep, day):
    """The drill in order, with today's tries of each: passed or shown, and the time."""
    rows = []
    for r in cat["drill"]:
        tries = [{"ok": bool(e.get("ok")), "seconds": e.get("seconds"), "at": e.get("at")}
                 for e in sorted(by_rep[r["id"]], key=lambda e: e.get("at") or "") if local_date(e.get("at")) == day]
        rows.append({"id": r["id"], "title": r["title"], "minutes": r["minutes"], "target": target_seconds(r, 1.0),
                     "problem": r["problem"], "tries": tries, "passed": any(t["ok"] for t in tries)})
    return rows


def pair_twins(xs):
    """Each due twin right after the rep it twins when both are in the list ((rep, mode, why) triples), so the two
    ways of the same problem are done back to back. A twin the user hasn't learned yet stays with the new reps: due recalls
    never wait behind a new one."""
    ids = {r["id"] for r, _, _ in xs}
    moves = lambda x: x[0].get("twin_of") in ids and x[1] == "recall"  # noqa: E731
    out = [x for x in xs if not moves(x)]
    for x in xs:
        if moves(x):
            i = next(i for i, y in enumerate(out) if y[0]["id"] == x[0]["twin_of"])
            while i + 1 < len(out) and out[i + 1][0].get("twin_of") == x[0]["twin_of"]:
                i += 1
            out.insert(i + 1, x)
    return out


def shortday(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}"


def item(r, st, mode, why, day, pace=1.0):
    """A rep as a row: what the queue and the deck lists show."""
    out = {"id": r["id"], "deck": r["deck"], "title": r["title"], "minutes": r["minutes"],
           "target": target_seconds(r, pace), "level": level(st),
           "box": st["box"], "due": st["due"].isoformat() if st["due"] else None, "best": st["best"],
           "tries": st["tries"], "last_ok": st["last_ok"], "patterns": r["patterns"], "problem": r["problem"],
           "order": r["order"], "variants": len(r.get("variants") or [])}
    if is_core(r):
        out.update(core=True, core_status=core_status(st), under_streak=st["under_streak"])
    if r.get("twin_of"):
        out["twin_of"] = r["twin_of"]
    if mode:
        out["mode"] = mode
        if why:
            out["routed"] = {"date": why[0].isoformat(), "problem": why[1], "toward": why[2], "quote": why[3],
                             "source": "round" if len(why) > 5 else "pair" if why[3] else "log"}
            if len(why) > 5:
                out["routed"]["round"] = why[5]
    return out


def streak(evs, day):
    """Days in a row, ending today or yesterday, with at least one rep."""
    days = {local_date(e.get("at")) for e in evs}
    d = day if day in days else day - dt.timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def face(base, mode, evs=None):
    """Which version of a rep the user gets: the base to type along with, and for a recall, the next in the rotation of
    base and variants (the base first, then each variant in turn), counted over their recalls of it."""
    vs = base.get("variants") or []
    if mode == "learn" or not vs:
        return base
    evs = events() if evs is None else evs
    early = early_ats(evs)
    if is_core(base):
        mine = [e for e in evs if e.get("id") == base["id"]]
        st = rep_state(mine, core=True)
        if st["under_streak"] < CORE_MEET_DAYS:
            return base  # first the circuit: the plain version until it's under five minutes
        since = [e for e in mine if e.get("mode") == "recall" and (e.get("id"), e.get("at")) not in early
                 and local_date(e.get("at")) > st["met_on"]]
        seq = vs + [base]  # then bend it: the variants first
        return seq[len(since) % len(seq)]
    # Real recalls only (a same-day extra doesn't move the rotation either), so the base comes first after a learn.
    n = sum(1 for e in evs if e.get("id") == base["id"] and e.get("mode") == "recall"
            and (e.get("id"), e.get("at")) not in early)
    seq = [base] + vs
    return seq[n % len(seq)]


def card(rid, mode):
    """One rep, ready to do: the starter, the target, and (for learn, or after) the reference and the notes."""
    cat = catalog()
    base = cat["by_id"].get(rid)
    if not base:
        raise KeyError(rid)
    evs = events()
    if base["variant_of"]:  # asked for a variant directly: it belongs to its base's schedule
        f, base = base, cat["by_id"][base["variant_of"]]
    else:
        f = face(base, mode, evs)
    pace, _ = pace_factor(evs, cat, base["deck"])
    imp = imports(f)
    mine = rep_state([e for e in evs if e.get("id") == base["id"]], core=is_core(base))
    return {"id": base["id"], "variant": f["id"] if f is not base else None, "deck": base["deck"], "title": f["title"],
            "base_title": base["title"], "minutes": f["minutes"], "target": target_seconds(f, pace), "pace": pace,
            "mode": mode, "name": f["name"], "starter": f["starter"], "cursor": reps_files.cursor_line(f["src"]),
            "reference": full_reference(f),
            "shape": f["shape"], "why": f["why"], "key_lines": f["key_lines"], "mistakes": f["mistakes"],
            "problem": f["problem"], "patterns": f["patterns"], "tests": f["tests"],
            "variants": len(base.get("variants") or []), "core": is_core(base),
            "core_status": core_status(mine) if is_core(base) else None,
            "under_streak": mine["under_streak"] if is_core(base) else 0,
            "core_meet": CORE_MEET_DAYS, "twin": twin_side(f, base, cat), "twin_of": base["twin_of"] or None,
            "prompt": f.get("prompt") or "", "set": base.get("set")}


def full_reference(rep):
    imp = imports(rep)
    return ("\n".join(imp) + "\n\n\n" if imp else "") + reference_code(rep)


def twin_side(f, base, cat):
    """The same problem done the other way, to read side by side: on a twin, the rep it twins (done just before it).
    Not the other way round: on the first of the pair it would be the answer to the rep that comes next. None for a
    variant (that's another problem). changed: the 0-based lines of the other version that differ from this one, by
    content (indentation and docstrings aside)."""
    if f is not base or not base["twin_of"]:
        return None
    other = cat["by_id"].get(base["twin_of"])
    if not other:
        return None
    import difflib
    mine, theirs = full_reference(base), full_reference(other)
    sm = difflib.SequenceMatcher(a=[x.strip() for x in mine.splitlines()], b=[x.strip() for x in theirs.splitlines()],
                                 autojunk=False)
    # The docstrings say which traversal to use, so they differ by design; the code is the comparison.
    doc = set()
    for node in ast.walk(ast.parse(theirs)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and ast.get_docstring(node):
            doc.update(range(node.body[0].lineno - 1, node.body[0].end_lineno))
    changed = sorted(j for tag, _, _, j1, j2 in sm.get_opcodes() if tag != "equal" for j in range(j1, j2)
                     if theirs.splitlines()[j].strip() and j not in doc)
    return {"id": other["id"], "title": other["title"], "reference": theirs, "changed": changed}


# ---------- checking and recording ----------

def check(rid, code, runner):
    """Run the rep's tests on their code (rid may name a variant). runner(cmd, cwd, timeout) -> (out, err, returncode
    or None on a timeout). Returns {passed, total, tests: [{src, status, detail}], load_error, missing, error_kind}."""
    r = catalog()["by_id"].get(rid)
    if not r:
        raise KeyError(rid)
    import pyrun  # mockroom/pyrun.py: the room's way of running their Python (deep recursion allowed, as LeetCode)
    with tempfile.TemporaryDirectory(prefix="rep-") as tmp:
        t = Path(tmp)
        (t / "candidate.py").write_text(code)
        (t / "reference.py").write_text(r["src"])
        (t / "api.json").write_text(json.dumps(r["api"]))
        # Two seconds a test (every reference runs in milliseconds; a mutant that's merely slow still gets caught),
        # and after a test that never finishes the rest aren't run, so a loop that never ends costs them seconds,
        # not the better part of a minute.
        out, err, rc = runner(pyrun.command(HARNESS) + ["candidate.py", "reference.py", "api.json", "result.json",
                                                        "--per-test", "2", "--stop-on-hang"], tmp, 30)
        try:
            res = json.loads((t / "result.json").read_text())
        except (OSError, ValueError):
            why = ("over 30 seconds in all. Likely an infinite loop, or far too slow" if rc is None
                   else (pyrun.clean(err).strip().splitlines() or ["no result"])[-1])
            res = {"tests": [], "load_error": f"The tests didn't finish: {why}"[:300], "missing": []}
    tests = res.get("tests") or []
    # Passing means every test the harness ran passed and none was skipped, as the harness counts them.
    res["total"] = max(len(tests), r["tests"]) if not res.get("load_error") else r["tests"]
    res["passed"] = sum(1 for x in tests if x["status"] == "passed")
    res["error_kind"] = error_kind(res)
    return res


ERROR_NAME = re.compile(r"\b([A-Z][a-zA-Z]*(?:Error|Exception))\b|(too slow)")


def error_kind(res):
    """The kind of the first thing that went wrong in a run (NameError, a wrong answer, too slow), for their record."""
    def name(text, fallback):
        m = ERROR_NAME.search(text or "")
        return (m.group(1) or m.group(2)) if m else fallback
    if res.get("load_error"):
        return name(res["load_error"], "didn't load")
    for t in res.get("tests") or []:
        if t["status"] == "error":
            return name(t.get("detail"), "error")
        if t["status"] == "failed":
            return "wrong answer"
    return None


def record(rid, mode, ok, seconds, variant=None, wall=None, runs=None, errors=None, queued=None, plan=None, day=None):
    """A finished rep. ok: every test passed (a rep the user gave up on is ok=False). seconds: the time the user was working on it
    (the page stops counting while the user's away); wall: the time it was open. runs and errors: how many test runs it
    took and the kind of each failed one. queued: how many reps today's queue held when the user started. Returns the new
    state of the day."""
    with LOCK:
        cat = catalog()
        r = cat["by_id"].get(rid)
        if not r or r["variant_of"]:
            raise KeyError(rid)
        v = cat["by_id"].get(variant) if variant else r
        if variant and (not v or v["variant_of"] != rid):
            raise ValueError("that variant isn't one of this rep's")
        if mode not in ("learn", "recall"):
            raise ValueError("mode must be learn or recall")
        try:
            seconds = max(0, int(round(float(seconds))))
            wall = max(seconds, int(round(float(wall)))) if wall is not None else seconds
            runs = max(0, int(runs or 0))
            queued = max(0, int(queued or 0))
        except (TypeError, ValueError, OverflowError):
            raise ValueError("seconds, wall, runs and queued must be numbers")
        if not isinstance(ok, bool):
            raise ValueError("ok must be true or false")
        errors = [str(x)[:40] for x in errors][:20] if isinstance(errors, list) else []
        pace, _ = pace_factor(events(), cat, r["deck"])
        target = target_seconds(v, pace)
        # Under five minutes means under five minutes: the bar has no grace (the other targets are guesses; it isn't).
        fast = ok and mode == "recall" and seconds <= (target if is_core(v) else target * GRACE)
        now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        ev = {"at": now, "kind": "rep", "deck": r["deck"], "id": rid, "mode": mode, "ok": ok, "seconds": seconds,
              "wall": wall, "target": target, "runs": runs, "errors": errors, "fast": fast}
        if variant:
            ev["variant"] = variant
        if queued:
            ev["queued"] = queued
        # The day's first rep keeps the new reps the page showed them then, so one the user was promised keeps its place
        # even if finishing another unlocks something that would sort ahead of it.
        today_ = dt.date.today()
        if isinstance(plan, list) and not any(local_date(e.get("at")) == today_ for e in events()):
            ev["plan"] = [str(x)[:80] for x in plan][:30]
        append(ev)
        return build(day)


# ---------- CLI ----------

def fmt_secs(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}" if s is not None else "-"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="show", choices=["show", "list"])
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    b = build(day)
    for f, why in b["broken"]:
        print(f"! {f}: {why}")
    if a.what == "list":
        for deck in DECK_ORDER:
            d = b["decks"][deck]
            print(f"\n{d['name']} ({', '.join(f'{v} {k}' for k, v in sorted(d['counts'].items()))})")
            for x in d["reps"]:
                print(f"  {x['level']:8} {x['title']:52} target {fmt_secs(x['minutes'] * 60):>5}  best {fmt_secs(x['best']):>5}"
                      + (f"  due {x['due']}" if x["due"] else ""))
        return
    q = b["queue"]
    print(f"Reps for {b['date']}: {len(q)} to do, about {b['minutes']} minutes. "
          f"{len(b['done'])} done today; {b['streak']}-day streak."
          + (f" {len(b['later'])} more saved for tomorrow (over the {b['budget']} minutes)." if b["later"] else ""))
    for x in q:
        why = f" ({x['routed']['problem']}, {x['routed']['date']})" if x.get("routed") else ""
        print(f"  {x['mode']:6} {DECK_NAMES[x['deck']]:15} {x['title']}{why}")
    print("\nDo them in the Mock Room: mockroom://reps")


if __name__ == "__main__":
    main()

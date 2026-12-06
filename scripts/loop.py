#!/usr/bin/env python3
"""The loop: a problem that beat them comes back the next day, from a blank editor; once the user solves it alone, a
slightly different problem follows.

NeetCode's account of how he got good (research/neetcode-learning/README.md, from "How I would learn Leetcode if I
could start over" and "My Theory of Learning Faster"): reading a solution and getting it to pass feels like
understanding, but it doesn't sink in from one go. Then "a month later" the same idea in another problem beats you
again, and you feel bad. His fix is plain repetition: "why not solve the same problem the next day?", while it's
fresh, which "might not take you more than like 15 minutes"; and the day after, "a slightly different problem", so
the new circuit doesn't overfit to the one problem and stays loose enough to extend.

A practice log tends to show exactly that failure: problems that beat you, and none of them tried again within
two days, so the one that does come back a week later beats you again.

So, from data/log.tsv alone (it never writes anything):
  again   every problem whose latest attempt beat them and that the user hasn't solved alone since. It's due the day after,
          to be written from a blank editor: a two-minute recall check doesn't count, because thinking you could
          write it is the exact trap. One that beat them in the last two days is fresh (about 15 minutes); an older
          one needs the solution re-read first, and only AGAIN_OLD_PER_DAY of those come up a day, so a backlog
          doesn't bury the fresh ones.
  next    once an again is solved alone, its sibling: a problem that builds on it in the bank, or else one of the
          same pattern the user hasn't tried, closest in difficulty and gentlest first. Offered for NEXT_DAYS days.
  stats   how the loop has gone: of the problems that beat them, how many came back while fresh, and stuck.

What counts: the first try at a problem on a day is that day's verdict (as everywhere in the room), "seen" imports
and two-minute recall checks aren't attempts, and "beat them" is today.tripped(): a fail; a hint with at least one
real algorithm hint from Pair; a Hint the user chose themselves when Pair gave none and the user asked nothing (the user looked it up
somewhere); or a hint logged by hand. A solve where the user only asked Pair about syntax is their own solve.

Usage: loop.py              today's agains and nexts
       loop.py --stats      how the loop has gone
"""
import argparse
import collections
import datetime as dt
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

AGAIN_FRESH_DAYS = 2   # beaten at most this many days ago: still fresh, so a straight rewrite from blank
AGAIN_OLD_PER_DAY = 2  # older agains a day, beyond the fresh ones
NEXT_DAYS = 7          # how long after an again is solved its sibling is offered
STATS_DAYS = 30
MINUTES = {"fresh": 15, "old": 25, "Easy": 15, "Medium": 25, "Hard": 40}
DIFF_RANK = {"Easy": 0, "Medium": 1, "Hard": 2}

_mods = {}


def practice_mod():
    """scripts/practice.py (the bank, their history, the stream), loaded by path and reloaded when it changes."""
    path = HERE / "practice.py"
    m = path.stat().st_mtime
    if _mods.get("practice", (None,))[0] != m:
        spec = importlib.util.spec_from_file_location("loop_practice", path)
        x = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(x)
        _mods["practice"] = (m, x)
    return _mods["practice"][1]


def lessons_mod():
    """scripts/lessons.py (what the room changed after their rounds), loaded by path and reloaded when it changes."""
    path = HERE / "lessons.py"
    m = path.stat().st_mtime
    if _mods.get("lessons", (None,))[0] != m:
        spec = importlib.util.spec_from_file_location("loop_lessons", path)
        x = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(x)
        _mods["lessons"] = (m, x)
    return _mods["lessons"][1]


def verdicts(rows, day):
    """Log slug -> the day's verdicts, oldest first: [(date, row)], one per day (the first real attempt that day),
    up to and including `day`. Rows are today.attempts() (a re-logged attempt counts once). A two-minute recall
    check isn't an attempt here: saying how it goes isn't writing it, and writing it is what an again asks."""
    out = collections.defaultdict(dict)
    for a in rows:
        if a.get("result") in ("seen", "recall") or not a.get("date"):
            continue
        try:
            d = dt.date.fromisoformat(a["date"])
        except ValueError:
            continue
        if d <= day:
            out[a["slug"]].setdefault(d, a)
    return {s: sorted(days.items()) for s, days in out.items()}


def chain(seq, tripped, day):
    """One problem's place in the loop on `day`, from its verdicts (oldest first):
      tripped_on   the day it last beat them (None: it never did, or the user has solved it alone since and that's older
                   than the window that matters to the caller)
      cleared_on   the first day after that the user solved it alone, if the user has
      today        today's verdict row, if the user tried it today
      pending      it beat them and the user hasn't solved it alone since (as of the end of today)
      was_pending  the same, as of this morning (so a try today was an again)
      pending_since  then, the day it had last beaten them before today"""
    trips = [i for i, (_, a) in enumerate(seq) if tripped(a)]
    out = {"tripped_on": None, "cleared_on": None, "today": None, "pending": False, "was_pending": False,
           "pending_since": None, "how": None}
    if seq and seq[-1][0] == day:
        out["today"] = seq[-1][1]
    before = [x for x in seq if x[0] < day]
    btrips = [i for i, (_, a) in enumerate(before) if tripped(a)]
    out["was_pending"] = bool(btrips) and btrips[-1] == len(before) - 1
    if out["was_pending"]:
        out["pending_since"] = before[btrips[-1]][0]
    if not trips:
        return out
    i = trips[-1]
    out["tripped_on"], row = seq[i]
    out["how"] = how(row)
    if i == len(seq) - 1:
        out["pending"] = True
    # For the sibling, what matters is the latest time it beat them that the user later solved alone, and the day the user did.
    for j in range(len(seq) - 1, -1, -1):
        if tripped(seq[j][1]):
            k = next((k for k in range(j + 1, len(seq)) if not tripped(seq[k][1])), None)
            if k is not None:
                out["cleared_on"], out["cleared_row"] = seq[k]
                break
    return out


def how(row):
    """How it beat them, in a few words."""
    if row.get("result") == "fail":
        return "fail"
    m = re.search(r"(\d+) hints?, (\d+) questions?", row.get("note") or "")
    if m and int(m.group(1)):
        n = int(m.group(1))
        return f"{n} hint{'s' if n != 1 else ''}"
    # Pair gave no hint, so the Hint was their own call: the user looked something up.
    return "logged as Hint"


def _view(p, practice):
    """A problem as the pages show it: LeetCode to solve on (Pair's there), NeetCode's video for afterwards."""
    log = practice.log_slug(p)
    return {"slug": p["slug"], "log_slug": log, "title": p["title"], "difficulty": p["difficulty"],
            "url": practice.url(p), "category": p["category"], "pattern": p["pattern"],
            "solution_url": (f"https://neetcode.io/problems/{p['nc']}/question" if p.get("nc")
                             else f"https://leetcode.com/problems/{p['slug']}/solutions/")}


def siblings(x, cat, tried_before, premium):
    """The problems that are "a slightly different problem" from x, best first: ones the bank says build on x (its
    own variations), then others of x's pattern; the same difficulty first, then easier, then harder (a Hard only
    after a Hard); then the ones on more of the trusted lists (Course Schedule II before Find Eventual Safe States:
    the lists agree on what the natural next step is), the gentler (higher LeetCode acceptance), the most asked."""
    out = []
    for p in cat["problems"]:
        if p["slug"] == x["slug"] or p["slug"] in tried_before:
            continue
        if p.get("premium") and not premium and not p.get("neetcode_only"):
            continue
        if x["slug"] in p.get("builds_on", []):
            rank = 0
        elif p["pattern"] == x["pattern"]:
            rank = 1
        else:
            continue
        d = DIFF_RANK[p["difficulty"]] - DIFF_RANK[x["difficulty"]]
        if p["difficulty"] == "Hard" and x["difficulty"] != "Hard":
            continue
        out.append(((rank, 0 if d == 0 else 1 if d < 0 else 2, -len(p.get("lists") or []), -(p.get("acceptance") or 0),
                     -p.get("asked", 0), p["slug"]), p))
    return [p for _, p in sorted(out, key=lambda t: t[0])]


def state(day=None, rows=None):
    """Everything the pages show about the loop on `day`:
      again       due today, best first: [{problem, tripped_on, how, fresh, minutes, days}]
      again_more  how many more are waiting (older ones beyond today's share)
      tomorrow    what beat them today, back tomorrow: [problem]
      next        siblings to do: [{problem, after: {title, slug}, cleared_on, minutes, twist}]
      done        today's agains and nexts, as tried: [{kind, problem, result, ok, twist?}]
      slugs       every problem in the loop right now, today's share or not: LeetCode slug -> {kind: again or
                  next, and for an again tripped_on, how, fresh, today (in today's share); for a next, after (its
                  problem's title)}, for Pair and Today
      stats       see stats()"""
    practice = practice_mod()
    t = practice.today_mod()
    day = day or dt.date.today()
    cat = practice.catalog()
    by_log = {practice.log_slug(p): p for p in cat["problems"]}
    rows = t.attempts(t.load_log()) if rows is None else rows
    seqs = verdicts(rows, day)
    try:
        premium = practice.focus(practice.events())["premium"]
    except Exception:  # a practice state file mid-write: no premium problems is the safe default
        premium = False

    again, tomorrow, done, cleared = [], [], [], []
    for log_slug, seq in seqs.items():
        p = by_log.get(log_slug)
        if not p:
            continue
        c = chain(seq, t.tripped, day)
        if c["today"] is not None and c["was_pending"]:
            ok = not t.tripped(c["today"])
            done.append({"kind": "again", "problem": _view(p, practice), "result": c["today"]["result"], "ok": ok,
                         "fresh": (day - c["pending_since"]).days <= AGAIN_FRESH_DAYS})
        if c["pending"] and c["tripped_on"] == day:
            tomorrow.append(_view(p, practice))
        elif c["pending"]:
            age = (day - c["tripped_on"]).days
            again.append({"problem": _view(p, practice), "tripped_on": c["tripped_on"].isoformat(), "how": c["how"],
                          "fresh": age <= AGAIN_FRESH_DAYS, "days": age,
                          "minutes": MINUTES["fresh" if age <= AGAIN_FRESH_DAYS else "old"]})
        # A sibling only once the latest time it beat them has been solved alone: while an again is waiting, its
        # next waits too.
        if c["cleared_on"] and not c["pending"] and (day - c["cleared_on"]).days <= NEXT_DAYS:
            cleared.append((c["cleared_on"], c["cleared_row"], p))

    # A mock round's problem is in the loop too (scripts/lessons.py): it isn't in the log, so its again is a redo in
    # the room's practice page, whose check says when it holds.
    try:
        lm = lessons_mod()
        r_due, r_tomorrow, r_done = lm.agains(day)
        r_nexts = lm.nexts(day)
    except Exception as e:  # a half-written lessons file mustn't take the loop down
        print(f"loop: lessons: {e!r}", file=sys.stderr)
        r_due, r_tomorrow, r_done, r_nexts = [], [], [], []
    again += r_due
    tomorrow += r_tomorrow
    done += r_done

    # Fresh first (the most recent first: that's the freshest memory), then the older ones, most recent first too.
    again.sort(key=lambda a: (not a["fresh"], a["days"], a["problem"]["title"]))
    old_done = sum(1 for d in done if d["kind"] == "again" and not d["fresh"])
    fresh = [a for a in again if a["fresh"]]
    old = [a for a in again if not a["fresh"]]
    share = max(0, AGAIN_OLD_PER_DAY - old_done)
    again_today = fresh + old[:share]

    # Siblings: each cleared problem gets the best sibling the user hadn't tried when the user cleared it. If the user has tried any
    # of its siblings since, that's its next done. One problem is never the sibling of two.
    # When the user tried each problem: log rows by their place in the log (it's written in order, so a row after the one
    # that cleared an again came after it, even the same day), accepted LeetCode submissions by date only.
    order = {id(a): i for i, a in enumerate(rows)}
    tried = collections.defaultdict(list)  # LeetCode slug -> [(date, log index or None)]
    for a in rows:
        q = by_log.get(a.get("slug"))
        if q and a.get("result") not in ("seen", "recall") and a.get("date"):
            try:
                tried[q["slug"]].append((dt.date.fromisoformat(a["date"]), order[id(a)]))
            except ValueError:
                continue
    for s, tries in practice.history().items():
        tried[s] += [(d, None) for d, r, *_ in tries if r == "accepted"]

    # A submission has only its date: one the day of the clear counts as after it (the user did the sibling that day).
    def after(t, when, idx):
        return t[1] > idx if t[1] is not None else t[0] >= when

    def prior(t, when, idx):
        return t[1] < idx if t[1] is not None else t[0] < when

    nexts, taken = [], set()
    for cleared_on, row, x in sorted(cleared, key=lambda c: (c[0], c[2]["slug"])):
        idx = order.get(id(row), -1)
        before = {s for s, ts in tried.items() if any(prior(t, cleared_on, idx) for t in ts)}
        sibs = siblings(x, cat, before, premium)
        did = next((s for s in sibs if s["slug"] not in taken
                    and any(after(t, cleared_on, idx) for t in tried.get(s["slug"], []))), None)
        if did:
            taken.add(did["slug"])
            when = min(t[0] for t in tried[did["slug"]] if after(t, cleared_on, idx))
            if when == day:
                seq = seqs.get(practice.log_slug(did), [])
                row = seq[-1][1] if seq and seq[-1][0] == day else None
                done.append({"kind": "next", "problem": _view(did, practice), "after": x["title"],
                             "result": row["result"] if row else "accepted", "ok": not (row and t.tripped(row)),
                             "twist": did.get("twist")})
            continue
        s = next((s for s in sibs if s["slug"] not in taken), None)
        if s:
            taken.add(s["slug"])
            nexts.append({"problem": _view(s, practice), "after": {"title": x["title"], "slug": x["slug"]},
                          "cleared_on": cleared_on.isoformat(), "minutes": MINUTES[s["difficulty"]],
                          "twist": s.get("twist"), "builds_on": x["slug"] in s.get("builds_on", [])})
    # What a round queued (the coach's picks, open once the round's own problem holds), after the log's own: those
    # are the bank's siblings of problems the user cleared; these, problems that bend what the round showed.
    by_slug = {p["slug"]: p for p in cat["problems"]}
    owed = {a["problem"]["slug"] for a in again}
    for opened, slug, why, l in r_nexts:
        p = by_slug.get(slug)
        if not p or slug in taken or slug in owed:
            continue
        taken.add(slug)
        later = [t[0] for t in tried.get(slug, []) if t[0] >= opened.date()]
        if later:
            if min(later) == day:
                seq = seqs.get(practice.log_slug(p), [])
                row = seq[-1][1] if seq and seq[-1][0] == day else None
                done.append({"kind": "next", "problem": _view(p, practice), "after": l.get("topic") or l.get("label"),
                             "result": row["result"] if row else "accepted", "ok": not (row and t.tripped(row)),
                             "twist": why})
            continue
        title = (l.get("topic") or "").strip() or "the round's problem"
        nexts.append({"problem": _view(p, practice), "after": {"title": f"{title}, from {l.get('label')}", "slug": None,
                                                               "round": l["round"]},
                      "cleared_on": opened.date().isoformat(), "minutes": MINUTES[p["difficulty"]], "twist": why,
                      "builds_on": False, "why": why})
    nexts.sort(key=lambda n: n["cleared_on"], reverse=True)

    share_now = {a["problem"]["slug"] for a in again_today}
    slugs = {a["problem"]["slug"]: {"kind": "again", "tripped_on": a["tripped_on"], "how": a["how"], "fresh": a["fresh"],
                                    "today": a["problem"]["slug"] in share_now} for a in again if a["problem"]["slug"]}
    slugs.update({n["problem"]["slug"]: {"kind": "next", "after": n["after"]["title"]} for n in nexts})
    return {"date": day.isoformat(), "again": again_today, "again_more": len(again) - len(again_today),
            "again_total": len(again), "tomorrow": tomorrow, "next": nexts, "done": done, "slugs": slugs,
            "minutes": sum(a["minutes"] for a in again_today) + sum(n["minutes"] for n in nexts),
            "stats": stats(seqs, t.tripped, day)}


def stats(seqs, tripped, day, days=STATS_DAYS):
    """How the loop has gone over the last `days` days. For every time a problem beat them: did it come back while
    fresh (within AGAIN_FRESH_DAYS), later, or not yet; and the next time the user tried it, did the user solve it alone?
      beaten       times a problem beat them (a problem beaten on two days counts twice)
      fresh        of those, tried again within AGAIN_FRESH_DAYS days
      later        tried again, but later than that
      waiting      not tried again yet
      stuck        the next try was solved alone
      beat_again   the next try beat them too
      fresh_stuck  stuck, of the fresh ones (the loop working as meant)"""
    out = collections.Counter()
    since = day - dt.timedelta(days=days)
    for seq in seqs.values():
        for i, (d, a) in enumerate(seq):
            if d < since or not tripped(a):
                continue
            out["beaten"] += 1
            if i + 1 == len(seq):
                out["waiting"] += 1
                continue
            nd, na = seq[i + 1]
            fresh = (nd - d).days <= AGAIN_FRESH_DAYS
            out["fresh" if fresh else "later"] += 1
            ok = not tripped(na)
            out["stuck" if ok else "beat_again"] += 1
            if fresh and ok:
                out["fresh_stuck"] += 1
    keys = ("beaten", "fresh", "later", "waiting", "stuck", "beat_again", "fresh_stuck")
    return {k: out[k] for k in keys} | {"days": days}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    s = state(day)
    st = s["stats"]
    if a.stats:
        print(f"Last {st['days']} days: needed help {st['beaten']} times.\n"
              f"Retried within {AGAIN_FRESH_DAYS} days: {st['fresh']} · later: {st['later']} · not yet: {st['waiting']}\n"
              f"Of those retried: {st['stuck']} solved alone, {st['beat_again']} needed help again")
        return
    print(f"The loop for {s['date']}:")
    if s["again"]:
        print("  Again, from blank:")
        for x in s["again"]:
            print(f"    {x['problem']['title']} ({x['how']}, {x['tripped_on']}; "
                  f"{'fresh' if x['fresh'] else 're-read the solution first'})  {x['problem']['url']}")
        if s["again_more"]:
            print(f"    and {s['again_more']} more, {AGAIN_OLD_PER_DAY} a day")
    for n in s["next"]:
        print(f"  Next, a variation: {n['problem']['title']} (after {n['after']['title']})  "
              f"{n['problem']['url']}")
    for p in s["tomorrow"]:
        print(f"  Tomorrow, again: {p['title']}")
    if not (s["again"] or s["next"] or s["tomorrow"]):
        print("  Nothing to redo.")
    sys.stdout.flush()


if __name__ == "__main__":
    main()

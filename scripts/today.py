#!/usr/bin/env python3
"""Print today's coding queue: spaced reviews that are due, the next core problems, and one unlabeled mixed problem.

Reads data/problems.tsv (the bank) and data/log.tsv (every attempt). Never writes anything.
Usage: today.py [--new N] [--reviews N] [--date YYYY-MM-DD]
"""
import argparse
import csv
import datetime as dt
import os
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "problems.tsv"
# PREP_LOG points a test run at a scratch copy, so test solves never land in their real log.
LOG = Path(os.environ.get("PREP_LOG") or ROOT / "data" / "log.tsv")

# Days until the next review, indexed by how many clean (cold) solves in a row the problem has.
# Widened from 3/7/14/30 after a 40-day simulation showed reviews piling up past the daily cap.
CLEAN_INTERVALS = [3, 8, 20, 45, 90]
INTERVAL_AFTER = {"fail": 1, "hint": 2}
# "seen" = solved before this system existed (imported from NeetCode), so it's due for a recall check right away.
# "recall" = passed that 2-minute check; it counts like a clean solve.
CLEAN = {"cold", "recall"}


def load_bank():
    with BANK.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_log():
    if not LOG.exists():
        return []
    with LOG.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


_COUNTS = re.compile(r"logged by Pair: (\d+) hints?, (\d+) questions?")


def _counts(row):
    m = _COUNTS.search(row.get("note") or "")
    mins = row.get("minutes") or ""
    return (int(m.group(1)), int(m.group(2)), int(mins) if mins.isdigit() else None) if m else None


def attempts(rows):
    """The log with each attempt once. Pair counts hints and questions per attempt, so two rows for the same problem
    on the same day whose counts (and minutes) only went up are one attempt logged twice (the user logged, then kept
    going and logged again): only the last of them stands. Counts that went down mean a fresh attempt. Rows without
    Pair's counts (a manual log, an old import) are always their own."""
    out = []
    last = {}  # (slug, date) -> index in out of that problem's latest row that day
    for a in rows:
        key = (a.get("slug"), a.get("date"))
        c = _counts(a)
        i = last.get(key)
        if i is not None and c is not None:
            p = _counts(out[i])
            if p is not None and c[0] >= p[0] and c[1] >= p[1] and (c[2] is None or p[2] is None or c[2] >= p[2]):
                out[i] = a  # the same attempt, logged again further on
                continue
        last[key] = len(out)
        out.append(a)
    return out


def tripped(row):
    """Did the problem itself beat them on this attempt? A fail, or a hint that was real help with the algorithm:
      - Pair's count says so ("2 hints, 3 questions");
      - or the user chose Hint with no help from Pair at all ("0 hints, 0 questions"): Pair suggests Cold then, so picking
        Hint is the user saying they peeked somewhere (NeetCode's solution, a video), and they're taken at their word;
      - or it was logged by hand (no Pair counts), also taken at its word.
    Pair also logs "hint" when the user only asked syntax questions ("0 hints, 3 questions"): the user still found the
    algorithm themselves, so that isn't a trip."""
    if row.get("result") == "fail":
        return True
    if row.get("result") != "hint":
        return False
    m = _COUNTS.search(row.get("note") or "")
    return m is None or int(m.group(1)) > 0 or int(m.group(2)) == 0


def problem_state(attempts):
    """Return (next_due_date, clean_streak) from one problem's attempts, oldest first."""
    streak = 0
    due = None
    last_day = None
    for a in attempts:
        day = dt.date.fromisoformat(a["date"])
        # The first try of a day is the verdict. A second approach right after (or a retype after seeing the answer)
        # is practice: it doesn't undo a clean solve, and it doesn't turn a fail into a pass.
        if a["result"] != "seen":
            if day == last_day:
                continue
            last_day = day
        if a["result"] == "seen":
            # An old solve that survives a long gap has already shown it sticks, so its first clean
            # result jumps straight to the 20-day rung instead of re-entering at 3 days.
            due, streak = day, 2
            continue
        if a["result"] in CLEAN:
            interval = CLEAN_INTERVALS[min(streak, len(CLEAN_INTERVALS) - 1)]
            streak += 1
        else:
            # A hint or a fail means it hasn't stuck yet, so the ladder starts over.
            interval = INTERVAL_AFTER[a["result"]]
            streak = 0
        due = day + dt.timedelta(days=interval)
    return due, streak


def pattern_units():
    """Map a bank category to (unit id, status, due date) from the learning map.

    The status lets a new category start with its understanding session; the due date (the earliest loop that
    needs the pattern) orders the queue, so the nearest loop's topics come before ones only a later loop needs.
    """
    units, loops = ROOT / "map" / "units.tsv", ROOT / "map" / "loops.tsv"
    if not units.exists():
        return {}
    dates = {}
    if loops.exists():
        with loops.open() as f:
            dates = {l["loop"]: l["date"] for l in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    out = {}
    with units.open() as f:
        for u in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            due = min((dates[l] for l in (u.get("loops") or "").split(",") if l in dates), default="9999-12-31")
            for c in (u.get("category") or "").split("|"):
                if c:
                    out[c] = (u["id"], u["status"], due)
    return out


def link(p):
    # Practice-bank problems ("plus") aren't on NeetCode, so they open on LeetCode.
    if p["tier"] == "plus":
        return f"https://leetcode.com/problems/{p['leetcode_slug']}/"
    return f"https://neetcode.io/problems/{p['neetcode_slug']}/question"


def build_queue(date, new=None, reviews=12, recalls=6, skip=()):
    """Today's queue as data, so the Mock Room shows exactly what this script prints.

    Returns {date, stats, done, recalls, due, due_total, fresh, mixed}: problems are bank rows; due entries carry their
    due date and clean streak; fresh entries carry the todo pattern unit their category needs first, if any; done lists
    what was already logged on this date. Today's work counts against today's caps, so logging a result shrinks the
    queue instead of refilling it. skip: LeetCode slugs shown elsewhere (the loop's agains, which are re-solved from
    blank rather than checked in two minutes, and its nexts), left out of the reviews, new problems and the mixed
    slot.
    """
    if new is None:
        new = 7 if date.weekday() >= 5 else 4

    bank = load_bank()
    by_slug = {p["neetcode_slug"]: p for p in bank}
    attempts = {}
    for a in globals()["attempts"](load_log()):
        attempts.setdefault(a["slug"], []).append(a)

    day = date.isoformat()
    done, new_today, recalled_today = [], 0, 0
    for slug, tries in attempts.items():
        # Only a problem's first real attempt counts: a second try at the same problem today isn't more work done.
        real = sorted((a for a in tries if a["result"] != "seen"), key=lambda a: a["date"])
        if real and real[0]["date"] == day:
            # The mixed slot is the one NC250 problem a day; core problems are Blind 75 and NeetCode 150. A problem from
            # the practice bank (scripts/practice.py) is extra work, so it doesn't use up the day's new-problem cap.
            # A solve from a practice set (its log note says so) is extra too, even for a NeetCode problem: it
            # shouldn't take the day's mixed slot or start a pattern out of the roadmap's order.
            tier = by_slug[slug]["tier"]
            practiced = "(practice set)" in (real[0].get("note") or "")  # the marker Pair and the Practice page write
            kind = ("recall" if len(real) < len(tries) else "practice" if tier == "plus" or practiced
                    else "mixed" if tier == "250" else "new")
            new_today += kind == "new"
            recalled_today += kind == "recall"
            done.append({"problem": by_slug[slug], "result": real[-1]["result"], "kind": kind})
        elif any(a["date"] == day for a in real):
            done.append({"problem": by_slug[slug], "result": real[-1]["result"], "kind": "review"})
    new = max(0, new - new_today)
    recalls = max(0, recalls - recalled_today)

    due, recall_list = [], []
    for slug, tries in attempts.items():
        tries = sorted(tries, key=lambda a: a["date"])
        if all(a["result"] == "seen" for a in tries):
            recall_list.append(by_slug[slug])
            continue
        when, streak = problem_state(tries)
        if when <= date and by_slug[slug].get("leetcode_slug") not in skip:
            due.append((when, streak, by_slug[slug]))
    due.sort(key=lambda t: (t[0], t[1]))
    order = {p["neetcode_slug"]: i for i, p in enumerate(bank)}
    recall_list.sort(key=lambda p: order[p["neetcode_slug"]])

    # Core = Blind 75 + NeetCode 150, in NeetCode's roadmap order.
    # NeetCode's roadmap order, but categories a near loop needs come first (stable sort keeps the roadmap order
    # inside each deadline).
    units = pattern_units()
    core = [p for p in bank if p["tier"] in ("75", "150")]
    core.sort(key=lambda p: units.get(p["category"], ("", "", "9999-12-31"))[2])
    # At most one new pattern a day: its understanding session takes one of the day's coding blocks, and two in one
    # day would crowd out the problems that make it stick.
    # A pattern started today (its first problem logged) is today's one new pattern.
    started = {units[d["problem"]["category"]][0] for d in done
               if d["kind"] == "new" and units.get(d["problem"]["category"], ("", ""))[1] == "todo"}
    fresh, new_patterns = [], set(started)
    for p in (p for p in core if p["neetcode_slug"] not in attempts and p.get("leetcode_slug") not in skip and new):
        unit = units.get(p["category"])
        if unit and unit[1] == "todo" and unit[0] not in new_patterns:
            if new_patterns:
                break
            new_patterns.add(unit[0])
        fresh.append(p)
        if len(fresh) == new:
            break

    # Mixed slot: an unseen NC250 Medium/Hard from a category whose core problems have all been tried,
    # shown without its category, so the job is spotting the pattern (interleaving), not executing a known one.
    covered = {c for c in {p["category"] for p in core}
               if all(p["neetcode_slug"] in attempts for p in core if p["category"] == c)}
    pool = [p for p in bank if p["tier"] == "250" and p["difficulty"] != "Easy"
            and p["category"] in covered and p["neetcode_slug"] not in attempts and p.get("leetcode_slug") not in skip]
    mixed_done = any(d["kind"] == "mixed" for d in done)
    mixed = random.Random(date.toordinal()).choice(pool) if pool and not mixed_done else None

    seen_before = {slug for slug, tries in attempts.items() if any(a["result"] == "seen" for a in tries)}
    new_total = sum(1 for p in core if p["neetcode_slug"] not in seen_before)
    new_done = sum(1 for p in core if p["neetcode_slug"] in attempts and p["neetcode_slug"] not in seen_before)

    # The pattern session goes before the first problem of a todo category only, so flag it once.
    flagged, fresh_out = set(started), []
    for p in fresh:
        unit = units.get(p["category"])
        pattern = None
        if unit and unit[1] == "todo" and unit[0] not in flagged:
            flagged.add(unit[0])
            pattern = unit[0]
        fresh_out.append({"problem": p, "pattern": pattern})

    return {
        "date": date,
        "stats": {"new_done": new_done, "new_total": new_total, "recalls_left": len(recall_list)},
        "done": done,
        "recalls": recall_list[:recalls],
        "due": [{"problem": p, "when": when, "streak": streak} for when, streak, p in due[:reviews]],
        "due_total": len(due),
        "fresh": fresh_out,
        "mixed": mixed,
        "mixed_done": mixed_done,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", type=int, help="new core problems to take today (default 4 on weekdays, 7 on weekends)")
    # Reviews can be the 2-minute check, so a higher cap is cheap; a low cap lets a hidden backlog build up.
    ap.add_argument("--reviews", type=int, default=12, help="max spaced reviews to show")
    # Six a day clears the 58 old solves in about ten days, which is what the user asked for (revise them all).
    ap.add_argument("--recalls", type=int, default=6, help="max recall checks of old solves to show")
    ap.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
    args = ap.parse_args()
    # The loop (scripts/loop.py) takes the problems that beat them: they're written again from blank there, so they
    # aren't two-minute reviews here. Loaded by path, and optional: the queue stands without it.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("today_loop", Path(__file__).resolve().parent / "loop.py")
        loop = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loop)
        lp = loop.state(args.date)
    except Exception as e:  # a bank not built yet, a file mid-edit
        print(f"(the loop didn't load: {e})")
        lp = None
    q = build_queue(args.date, args.new, args.reviews, args.recalls, skip=set(lp["slugs"]) if lp else ())
    stats = q["stats"]

    print(f"Queue for {args.date}  (NeetCode 150: {stats['new_done']}/{stats['new_total']} new problems done,"
          f" {stats['recalls_left']} old solves still to recall)\n")

    if q["done"]:
        print("Done today: " + ", ".join(f"{d['problem']['name']} ({d['result']})" for d in q["done"]) + "\n")

    if lp and (lp["again"] or lp["next"]):
        print("Again, from blank (older ones: re-read the solution first):")
        for a in lp["again"]:
            p = a["problem"]
            print(f"  - {p['title']} [{p['difficulty']}], last try {a['tripped_on']} ({a['how']})"
                  f"{'' if a['fresh'] else ', re-read first'}: {p['url']}")
        if lp["again_more"]:
            print(f"  ({lp['again_more']} more waiting, 2 a day)")
        for n in lp["next"]:
            p = n["problem"]
            print(f"  - Next, a variation: {p['title']} [{p['difficulty']}], after {n['after']['title']}: {p['url']}")
        print()

    if q["recalls"]:
        print("Recall checks (2 min each: pattern, invariant, complexity, code sketch; log 'recall', or re-solve it):")
        for p in q["recalls"]:
            print(f"  - {p['name']} [{p['difficulty']}]: {link(p)}")
        print()

    print("Reviews due (same 2-min check):")
    for d in q["due"]:
        p = d["problem"]
        print(f"  - {p['name']} [{p['difficulty']}], due {d['when']}, clean streak {d['streak']}: {link(p)}")
    if not q["due"]:
        print("  - none")
    if q["due_total"] > args.reviews:
        print(f"  ({q['due_total'] - args.reviews} more due, oldest first; run with --reviews {q['due_total']} to see them all)")

    print("\nNew core problems (timer: 25 min for a Medium, 40 for a Hard; then watch the solution):")
    for f in q["fresh"]:
        p = f["problem"]
        if f["pattern"]:
            print(f"  * Learn the pattern first ({p['category']}): /prep learn {f['pattern']}")
        tag = "new, Blind 75" if p["tier"] == "75" else "new"
        print(f"  - {p['name']} [{p['difficulty']}, {p['category']}, {tag}]: {link(p)}")
    if not q["fresh"]:
        print("  - today's new problems are done" if stats["new_done"] < stats["new_total"]
              else "  - core list finished: do 2 mixed problems instead")

    mixed = q["mixed"]
    print("\nMixed, unlabeled (name the pattern before coding):")
    print(f"  - {mixed['name']} [{mixed['difficulty']}]: {link(mixed)}" if mixed
          else "  - done for today" if q["mixed_done"] else "  - unlocks when you finish a category")


if __name__ == "__main__":
    main()

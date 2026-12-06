#!/usr/bin/env python3
"""The learning map: what to learn next, why, and by when.

Reads map/units.tsv, map/loops.tsv and map/capacity.tsv. A unit is due by the earliest loop that needs it, and a
prerequisite is due as early as anything that depends on it.

  map.py                         where you stand per area, the next units with reasons, proofs pending
  map.py plan [--weekday H] [--weekend H] [--proof H] [--all]
                                 a dated schedule for every remaining unit (learning plus its proof)
  map.py show <id>               the full unit from its area file
  map.py set <id> <todo|learned|proved> [note]
  map.py loop <loop> <YYYY-MM-DD> [yes|planned|estimate]          move a loop's date
  map.py addloop <loop> <YYYY-MM-DD> <yes|planned|estimate> <name> [what]
  map.py tag <loop> <unit id> [<unit id> ...]                      this loop needs these units
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "map"
UNITS = MAP / "units.tsv"
LOOPS = MAP / "loops.tsv"
CAPACITY = MAP / "capacity.tsv"
AREA_FILES = {
    "dsa": "dsa.md", "behavioral": "behavioral.md", "frontend": "frontend.md", "data": "data.md",
    "system-design": "system-design.md", "lld": "lld.md", "fundamentals": "fundamentals.md",
    "resume": "resume.md", "practical": "practical.md",
}
UNIT_COLUMNS = ["id", "area", "title", "hours", "priority", "loops", "needs", "status", "updated", "note", "category"]
LOOP_COLUMNS = ["loop", "name", "date", "firm", "what"]
STATUSES = ("todo", "learned", "proved")
FIRMS = ("yes", "planned", "estimate")
FAR = dt.date(2099, 1, 1)


# ---------- files ----------

def read_tsv(path):
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_tsv(path, rows, columns):
    """Atomic: write a temp file, then rename, so a failure can never leave a half-written map."""
    clean = [{c: re.sub(r"[\t\r\n]+", " ", str(r.get(c, "") or "")) for c in columns} for r in rows]
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n",
                               quoting=csv.QUOTE_NONE, quotechar=None, escapechar="\\")
            w.writeheader()
            w.writerows(clean)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def split(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def validate(units, loops):
    """Hand edits (by Claude or the weekly review) must not silently break the map; say what's wrong instead."""
    problems = []
    ids = {u.get("id") for u in units}
    for u in units:
        uid = u.get("id") or "?"
        if any(u.get(c) is None for c in UNIT_COLUMNS):
            problems.append(f"{uid}: wrong number of columns")
            continue
        if u["area"] not in AREA_FILES:
            problems.append(f"{uid}: unknown area {u['area']}")
        if u["priority"] not in ("1", "2", "3"):
            problems.append(f"{uid}: priority must be 1, 2 or 3")
        if u["status"] not in STATUSES:
            problems.append(f"{uid}: status must be one of {', '.join(STATUSES)}")
        try:
            float(u["hours"])
        except ValueError:
            problems.append(f"{uid}: hours must be a number")
        for l in split(u["loops"]):
            if l not in loops:
                problems.append(f"{uid}: loop {l} isn't in loops.tsv")
        for n in split(u["needs"]):
            if n not in ids:
                problems.append(f"{uid}: needs {n}, which doesn't exist")
    for l in loops.values():
        try:
            dt.date.fromisoformat(l["date"])
        except (TypeError, ValueError):
            problems.append(f"loop {l.get('loop')}: bad date {l.get('date')}")
    for p in problems:
        print(f"map warning: {p}", file=sys.stderr)
    return not problems


def load():
    units = read_tsv(UNITS)
    loops = {l["loop"]: l for l in read_tsv(LOOPS)}
    validate(units, loops)
    units = [u for u in units if all(u.get(c) is not None for c in UNIT_COLUMNS)]
    by_id = {u["id"]: u for u in units}
    for i, u in enumerate(units):
        u["order"] = i
        known = [l for l in split(u["loops"]) if l in loops and valid_date(loops[l]["date"])]
        first = min(known, key=lambda l: loops[l]["date"]) if known else None
        u["due"] = dt.date.fromisoformat(loops[first]["date"]) if first else FAR
        u["due_loop"] = loops[first] if first else None
    # A prerequisite inherits the earliest deadline of anything that needs it.
    changed = True
    while changed:
        changed = False
        for u in units:
            for n in split(u["needs"]):
                p = by_id.get(n)
                if p and u["due"] < p["due"]:
                    p["due"], p["due_loop"], changed = u["due"], u["due_loop"], True
    return units, loops


def valid_date(s):
    try:
        dt.date.fromisoformat(s)
        return True
    except (TypeError, ValueError):
        return False


def key(u):
    # Deadline first; among equal deadlines, must-haves before nice-to-haves, then the order the area file teaches.
    return (u["due"], int(u["priority"]), u["order"])


def why(u):
    loop = u["due_loop"]
    if not loop:
        return "no loop needs it yet"
    when = u["due"].strftime("%a %b %d").replace(" 0", " ")
    tag = {"yes": "", "planned": ", planned", "estimate": ", estimated"}.get(loop["firm"], "")
    return f"needed for {loop['name']} ({when}{tag})"


def queue_driven(u):
    # Pattern units ride on the coding queue: learned the day their category starts, inside the coding blocks.
    return bool(u["category"])


# ---------- data (the CLI views below and the Mock Room both read these) ----------

def area_stats(units):
    """Per area, in the map's order: unit counts by status and the must-have hours still to learn."""
    by_area = {}
    for u in units:
        by_area.setdefault(u["area"], []).append(u)
    out = []
    for area, us in by_area.items():
        c = {s: sum(1 for u in us if u["status"] == s) for s in STATUSES}
        left = sum(float(u["hours"]) for u in us if u["status"] == "todo" and u["priority"] != "3")
        out.append({"area": area, **c, "hours_left": left})
    return out


def next_up(units, n=5):
    """The units to learn next: todo, not optional, not taught by the coding queue, prerequisites done."""
    done = {u["id"] for u in units if u["status"] != "todo" or queue_driven(u)}
    ready = [u for u in units if u["status"] == "todo" and u["priority"] != "3" and not queue_driven(u)
             and set(split(u["needs"])) <= done]
    return sorted(ready, key=key)[:n]


def to_prove(units, n=5):
    return sorted((u for u in units if u["status"] == "learned"), key=key)[:n]


def unit_section(u):
    """The unit's section of its area file, from its "## `id`" heading to the next one; None if it has none."""
    text = (MAP / AREA_FILES[u["area"]]).read_text()
    m = re.search(rf"^## `{re.escape(u['id'])}`.*?(?=^## `|\Z)", text, re.S | re.M)
    return m.group(0).strip() if m else None


# ---------- views ----------

def overview(units, today):
    print(f"The map, {today}\n")
    print(f"{'area':<15}{'proved':>7}{'learned':>9}{'todo':>6}{'hours left':>12}")
    for a in area_stats(units):
        print(f"{a['area']:<15}{a['proved']:>7}{a['learned']:>9}{a['todo']:>6}{a['hours_left']:>11.1f}h")

    print("\nCoding-pattern units are taught when the daily queue reaches their category; today.py flags them.")
    print("\nNext up (learn):")
    for u in next_up(units):
        late = " LATE" if u["due"] <= today else ""
        print(f"  {u['id']:<16}{u['title']} ({u['hours']} h). {why(u)}{late}")
    pending = to_prove(units)
    if pending:
        print("\nLearned, not yet proved (the check is in `map.py show <id>`):")
        for u in pending:
            print(f"  {u['id']:<16}{u['title']}. {why(u)}")


def capacity_for(day, weekday, weekend, windows):
    for w in windows:
        if w["start"] <= day.isoformat() <= w["end"]:
            return float(w["weekend"] if day.weekday() >= 5 else w["weekday"])
    return weekend if day.weekday() >= 5 else weekday


def schedule(units, today, weekday, weekend, proof, include_optional):
    """Lay every remaining unit (learning plus its proof) onto the calendar, deadline first.

    Returns {windows, scheduled, unscheduled, cycle}: scheduled units gain "start" and "finish" dates; unscheduled
    ones didn't fit within a year; cycle lists units that wait on each other and so can never start.
    """
    windows = read_tsv(CAPACITY)
    if weekday <= 0 and weekend <= 0 and not any(float(w["weekday"]) or float(w["weekend"]) for w in windows):
        raise ValueError("No hours to schedule: --weekday and --weekend are both 0.")
    planned = [u for u in units if u["status"] == "todo" and not queue_driven(u)
               and (include_optional or u["priority"] != "3")]
    planned_ids = {u["id"] for u in planned}
    # Needs outside this plan (already learned, taught by the queue, optional and left out) don't block.
    done = {u["id"] for u in units if u["id"] not in planned_ids}
    queue = sorted(planned, key=key)
    remaining = {u["id"]: float(u["hours"]) + proof for u in queue}
    scheduled, cycle, day = [], [], today
    left = capacity_for(day, weekday, weekend, windows)
    horizon = today + dt.timedelta(days=365)
    while queue and day <= horizon:
        if left <= 1e-9:
            day += dt.timedelta(days=1)
            left = capacity_for(day, weekday, weekend, windows)
            continue
        u = next((x for x in queue if set(split(x["needs"])) <= done), None)
        if u is None:
            cycle = list(queue)
            break
        if "start" not in u:
            u["start"] = day
        take = min(left, remaining[u["id"]])
        remaining[u["id"]] -= take
        left -= take
        if remaining[u["id"]] <= 1e-9:
            u["finish"] = day
            done.add(u["id"])
            queue.remove(u)
            scheduled.append(u)
    return {"windows": windows, "scheduled": scheduled, "unscheduled": queue, "cycle": cycle}


def is_late(u):
    # Learning on the day of the interview itself is too late to count.
    return u["finish"] >= u["due"]


def plan(units, today, weekday, weekend, proof, include_optional):
    try:
        sch = schedule(units, today, weekday, weekend, proof, include_optional)
    except ValueError as e:
        sys.exit(str(e))
    if sch["cycle"]:
        print("These units wait on each other in a cycle, so they can't be scheduled: "
              + ", ".join(x["id"] for x in sch["cycle"]), file=sys.stderr)
    windows = sch["windows"]
    print(f"Schedule from {today}: {weekday:g} h on weekdays, {weekend:g} h on weekends"
          + (f" (except {', '.join(w['why'] for w in windows)})" if windows else "")
          + f". Each unit includes {proof:g} h for its proof. The coding queue is on top of this.\n")
    print(f"{'start':<11}{'finish':<11}{'unit':<17}{'h':>5}  due")
    for u in sch["scheduled"]:
        due = "" if u["due"] == FAR else u["due"].isoformat()
        mark = f"  LATE by {(u['finish'] - u['due']).days + 1} d" if is_late(u) else ""
        print(f"{u['start'].isoformat():<11}{u['finish'].isoformat():<11}{u['id']:<17}"
              f"{float(u['hours']) + proof:>5g}  {due}{mark}")
    if sch["unscheduled"]:
        print(f"\nNot scheduled within a year at these hours: {', '.join(u['id'] for u in sch['unscheduled'])}.")
    lates = [u for u in sch["scheduled"] if is_late(u)]
    if lates:
        print(f"\n{len(lates)} unit(s) finish on or after their loop. Options: more hours on some days, drop a "
              "priority-2 unit, or accept that the loop gets that area at a lighter depth.")


def show(units, uid):
    u = next((x for x in units if x["id"] == uid), None)
    if not u:
        sys.exit(f"No unit {uid}. Ids are in map/units.tsv.")
    print(f"[{u['status']}] {why(u)}. Loops: {u['loops'] or 'none'}.\n")
    print(unit_section(u) or f"(no section for {uid} in {AREA_FILES[u['area']]})")


# ---------- edits ----------

def change_status(uid, status, note=""):
    """Set a unit's status and append a dated note. Returns the previous status; raises ValueError on bad input."""
    if status not in STATUSES:
        raise ValueError(f"Status must be one of {', '.join(STATUSES)}.")
    rows = read_tsv(UNITS)
    for r in rows:
        if r["id"] == uid:
            before = r["status"]
            r["status"], r["updated"] = status, dt.date.today().isoformat()
            if note:
                r["note"] = (r["note"] + "; " if r["note"] else "") + f"{dt.date.today()}: {note}"
            write_tsv(UNITS, rows, UNIT_COLUMNS)
            return before
    raise ValueError(f"No unit {uid}.")


def set_status(uid, status, note):
    try:
        change_status(uid, status, note)
    except ValueError as e:
        sys.exit(str(e))
    print(f"{uid} is now {status}.")


def set_loop(loop, date, firm):
    dt.date.fromisoformat(date)
    if firm and firm not in FIRMS:
        sys.exit(f"Firmness must be one of {', '.join(FIRMS)}.")
    rows = read_tsv(LOOPS)
    for r in rows:
        if r["loop"] == loop:
            r["date"] = date
            if firm:
                r["firm"] = firm
            write_tsv(LOOPS, rows, LOOP_COLUMNS)
            print(f"{loop} moved to {date}.")
            return
    sys.exit(f"No loop {loop}. Add it with `map.py addloop`.")


def add_loop(loop, date, firm, name, what):
    dt.date.fromisoformat(date)
    if firm not in FIRMS:
        sys.exit(f"Firmness must be one of {', '.join(FIRMS)}.")
    if not re.fullmatch(r"[a-z0-9-]+", loop):
        sys.exit("Loop ids are lowercase letters, digits and dashes, like acme-oa.")
    rows = read_tsv(LOOPS)
    if any(r["loop"] == loop for r in rows):
        sys.exit(f"Loop {loop} exists; use `map.py loop` to move it.")
    rows.append({"loop": loop, "name": name, "date": date, "firm": firm, "what": what or name})
    write_tsv(LOOPS, rows, LOOP_COLUMNS)
    print(f"Added {loop} on {date}. Tag the units it needs with `map.py tag {loop} <ids>`.")


def tag(loop, ids):
    if loop not in {l["loop"] for l in read_tsv(LOOPS)}:
        sys.exit(f"No loop {loop}. Add it with `map.py addloop` first.")
    rows = read_tsv(UNITS)
    known = {r["id"] for r in rows}
    missing = [i for i in ids if i not in known]
    if missing:
        sys.exit(f"No such unit(s): {', '.join(missing)}.")
    for r in rows:
        if r["id"] in ids and loop not in split(r["loops"]):
            r["loops"] = ",".join(split(r["loops"]) + [loop])
    write_tsv(UNITS, rows, UNIT_COLUMNS)
    print(f"{loop} now needs: {', '.join(ids)}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="overview")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--date", help="pretend today is YYYY-MM-DD")
    # The plan's default day: one or two 50-minute learning blocks plus a proof block on weekdays, about four on
    # weekend days (plan.md). Pattern sessions live inside the coding blocks and aren't counted here.
    ap.add_argument("--weekday", type=float, default=2.0)
    ap.add_argument("--weekend", type=float, default=4.0)
    ap.add_argument("--proof", type=float, default=0.5, help="hours added to each unit for its proof check")
    ap.add_argument("--all", action="store_true", help="include priority-3 (optional) units in the plan")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    if a.cmd == "set":
        if len(a.args) < 2:
            sys.exit("Usage: map.py set <id> <todo|learned|proved> [note]")
        return set_status(a.args[0], a.args[1], " ".join(a.args[2:]))
    if a.cmd == "loop":
        if len(a.args) < 2:
            sys.exit("Usage: map.py loop <loop> <YYYY-MM-DD> [yes|planned|estimate]")
        return set_loop(a.args[0], a.args[1], a.args[2] if len(a.args) > 2 else "")
    if a.cmd == "addloop":
        if len(a.args) < 4:
            sys.exit("Usage: map.py addloop <loop> <YYYY-MM-DD> <yes|planned|estimate> <name> [what]")
        return add_loop(a.args[0], a.args[1], a.args[2], a.args[3], " ".join(a.args[4:]))
    if a.cmd == "tag":
        if len(a.args) < 2:
            sys.exit("Usage: map.py tag <loop> <unit id> [<unit id> ...]")
        return tag(a.args[0], a.args[1:])
    units, _ = load()
    if a.cmd == "overview":
        overview(units, today)
    elif a.cmd == "plan":
        plan(units, today, a.weekday, a.weekend, a.proof, a.all)
    elif a.cmd == "show":
        if not a.args:
            sys.exit("Usage: map.py show <id>")
        show(units, a.args[0])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

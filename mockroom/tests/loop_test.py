#!/usr/bin/env python3
"""The loop (scripts/loop.py) on made-up logs: what comes back as an again, when, what clears it, which sibling
follows, and what the core lane in scripts/reps.py does with a made-up rep history.

Runs on scratch files only (PREP_LOG, PRACTICE_STATE, PAIR_SOLUTIONS, REPS_STATE point into a temp folder), against
the real bank. Usage: python3 mockroom/tests/loop_test.py
"""
import csv
import datetime as dt
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="loop-test-"))
LOG = TMP / "log.tsv"
os.environ.update(PREP_LOG=str(LOG), PRACTICE_STATE=str(TMP / "practice.jsonl"),
                  PAIR_SOLUTIONS=str(TMP / "solutions.jsonl"), REPS_STATE=str(TMP / "reps.jsonl"),
                  PAIR_JOURNAL=str(TMP / "pair.jsonl"), ACTIVITY_LOG=str(TMP / "activity.jsonl"),
                  LESSONS_STATE=str(TMP / "lessons.jsonl"), MOCKROOM_SESSIONS=str(TMP / "mocks"))
for f in ("practice.jsonl", "solutions.jsonl", "reps.jsonl", "pair.jsonl", "activity.jsonl", "lessons.jsonl"):
    (TMP / f).write_text("")
assert ROOT / "data" not in LOG.parents


def load(name):
    spec = importlib.util.spec_from_file_location(f"t_{name}", ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


loop = load("loop")
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail) if detail and not ok else ''}")


D = dt.date(2026, 12, 2)
day = lambda n: (D + dt.timedelta(days=n)).isoformat()  # noqa: E731


def write(rows):
    with LOG.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["date", "slug", "name", "result", "minutes", "note"])
        for r in rows:
            w.writerow(r)


def state(on):
    return loop.state(D + dt.timedelta(days=on))


def titles(xs):
    return [x["problem"]["title"] for x in xs]


PAIR = lambda h, q=0: f"logged by Pair: {h} hint{'s' if h != 1 else ''}, {q} question{'s' if q != 1 else ''}"  # noqa: E731

# 1. A fail today: nothing today, back tomorrow; tomorrow it's a fresh again.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)]])
s0, s1 = state(0), state(1)
check("a fail is back tomorrow, not today", titles(s0["again"]) == [] and [p["title"] for p in s0["tomorrow"]] == ["Course Schedule"])
check("tomorrow it's a fresh again", titles(s1["again"]) == ["Course Schedule"] and s1["again"][0]["fresh"], s1["again"])
check("Pair knows it's an again, and that it's in today's share", s1["slugs"].get("course-schedule", {}).get("kind") == "again"
      and s1["slugs"]["course-schedule"]["today"])

# 2. Solved alone the next day: it stuck; a sibling that builds on it is next; the again is done today.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule", "Course Schedule", "cold", "12", PAIR(0)]])
s1 = state(1)
check("solved alone, it leaves the agains", titles(s1["again"]) == [])
check("and today's done says it stuck", [(d["kind"], d["ok"]) for d in s1["done"]] == [("again", True)], s1["done"])
check("its sibling is next: the one that builds on it", titles(s1["next"]) == ["Course Schedule II"], titles(s1["next"]))
check("the sibling is named as a variation", s1["next"] and s1["next"][0]["builds_on"])
check("the stream won't hand the sibling out unlabeled", "course-schedule-ii" in load("practice").loop_nexts(D + dt.timedelta(days=1)))

# 3. The sibling done: next is done, and nothing new is offered for Course Schedule.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule", "Course Schedule", "cold", "12", PAIR(0)],
       [day(2), "course-schedule-ii", "Course Schedule II", "cold", "20", PAIR(0)]])
s2 = state(2)
check("the sibling done, no next is left", titles(s2["next"]) == [], titles(s2["next"]))
check("and it shows as today's next, solved", [(d["kind"], d["ok"]) for d in s2["done"]] == [("next", True)], s2["done"])

# 3b. Cleared, then beaten again before doing the sibling: the next waits until the again is solved alone again.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule", "Course Schedule", "cold", "12", PAIR(0)],
       [day(3), "course-schedule", "Course Schedule", "fail", "30", PAIR(4)]])
check("no next while its again is waiting", titles(state(3)["next"]) == [] and titles(state(4)["next"]) == [] and
      titles(state(4)["again"]) == ["Course Schedule"], titles(state(4)["next"]))

# 3c. The sibling tried earlier the same day the user cleared it isn't its next done; one problem isn't two problems' next.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule-ii", "Course Schedule II", "fail", "30", PAIR(4)],
       [day(1), "course-schedule", "Course Schedule", "cold", "12", PAIR(0)]])
s1 = state(1)
check("a sibling tried before the clear (same day) isn't the next done", not any(d["kind"] == "next" for d in s1["done"])
      and titles(s1["next"]) and titles(s1["next"]) != ["Course Schedule II"], (titles(s1["next"]), s1["done"]))

# 4. Beat them again on the again: back tomorrow, fresh again.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule", "Course Schedule", "hint", "25", PAIR(2)]])
s1, s2 = state(1), state(2)
check("an again that beat them again is done today, not ok", [(d["kind"], d["ok"]) for d in s1["done"]] == [("again", False)])
check("and comes back tomorrow", [p["title"] for p in s1["tomorrow"]] == ["Course Schedule"] and titles(s2["again"]) == ["Course Schedule"])
check("no sibling yet", titles(s2["next"]) == [])

# 5. What doesn't count: syntax questions only aren't a trip; a two-minute recall doesn't clear an again; a second
#    try the same day isn't the verdict.
write([[day(0), "merge-intervals", "Merge Intervals", "hint", "16", PAIR(0, 4)]])
check("a solve with only syntax questions isn't an again", titles(state(1)["again"]) == [] and state(0)["tomorrow"] == [])
write([[day(0), "merge-intervals", "Merge Intervals", "hint", "16", PAIR(3, 4)],
       [day(1), "merge-intervals", "Merge Intervals", "recall", "2", "logged in the Mock Room"]])
check("a recall check doesn't clear it (it's written from blank)", titles(state(2)["again"]) == ["Merge Intervals"], titles(state(2)["again"]))
write([[day(0), "merge-intervals", "Merge Intervals", "cold", "16", PAIR(0)],
       [day(0), "merge-intervals", "Merge Intervals", "fail", "30", "logged in the Mock Room"]])
check("the day's first try is the verdict", titles(state(1)["again"]) == [] and state(0)["tomorrow"] == [])
write([[day(0), "merge-intervals", "Merge Intervals", "hint", "16", "logged in the Mock Room"]])
check("a hint logged by hand counts as one", [p["title"] for p in state(0)["tomorrow"]] == ["Merge Intervals"])
write([[day(0), "binary-search", "Binary Search", "hint", "4", PAIR(0, 0)]])
check("a Hint they chose with no Pair help at all counts (they looked it up)", [p["title"] for p in state(0)["tomorrow"]] == ["Binary Search"]
      and state(1)["again"][0]["how"] == "logged as Hint")

# 6. A backlog: every fresh one, and two older ones a day, most recent first; done older ones use up the share.
old = [("kth-smallest-integer-in-bst", "Kth Smallest", -7), ("clone-graph", "Clone Graph", -8),
       ("climbing-stairs", "Climbing Stairs", -9), ("reverse-bits", "Reverse Bits", -10)]
rows = [[day(n), s, t, "fail", "30", PAIR(4)] for s, t, n in old]
rows += [[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
         [day(0), "merge-intervals", "Merge Intervals", "hint", "16", PAIR(3)]]
write(rows)
s1 = state(1)
check("fresh ones first, then two older ones", [a["fresh"] for a in s1["again"]] == [True, True, False, False], s1["again"])
check("the older ones most recent first", titles(s1["again"])[2:] == ["Kth Smallest Element In a Bst", "Clone Graph"], titles(s1["again"]))
check("the rest wait", s1["again_more"] == 2 and s1["again_total"] == 6)
check("an older one says re-read first; a fresh one doesn't", s1["again"][2]["minutes"] > s1["again"][0]["minutes"])
write(rows + [[day(1), "kth-smallest-integer-in-bst", "Kth Smallest", "cold", "20", PAIR(0)]])
s1 = state(1)
check("an older one done today uses up the share", len([a for a in s1["again"] if not a["fresh"]]) == 1, s1["again"])

# 7. The record: of the times a problem beat them, how many came back while fresh, and stuck.
write([[day(0), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)],
       [day(1), "course-schedule", "Course Schedule", "cold", "12", PAIR(0)],
       [day(-9), "clone-graph", "Clone Graph", "fail", "30", PAIR(4)],
       [day(0), "clone-graph", "Clone Graph", "fail", "30", PAIR(4)]])
st = state(1)["stats"]
check("the record counts each time it beat them", st["beaten"] == 3, st)
check("fresh and later are told apart", st["fresh"] == 1 and st["later"] == 1 and st["waiting"] == 1, st)
check("and whether it stuck", st["stuck"] == 1 and st["beat_again"] == 1 and st["fresh_stuck"] == 1, st)

# 8. The core lane in reps.py: daily until under five on two days in a row, then spaced; slow again, daily again.
write([])  # no problem pulling a block in: the core lane alone
reps = load("reps")
at = lambda n, h=20: f"{day(n)}T{h:02d}:00:00-05:00"  # noqa: E731
ev = lambda n, mode, secs, ok=True, h=20: {"at": at(n, h), "kind": "rep", "deck": "blocks", "id": "binary-search",  # noqa: E731
                                           "mode": mode, "ok": ok, "seconds": secs}
st = reps.rep_state([ev(0, "learn", 200)])
check("a core rep comes back the next day after its type-along", st["due"] == D + dt.timedelta(days=1) and reps.core_status(st) == "building")
st = reps.rep_state([ev(0, "learn", 200), ev(1, "recall", 250)])
check("under five once: still daily", st["due"] == D + dt.timedelta(days=2) and st["under_streak"] == 1)
st = reps.rep_state([ev(0, "learn", 200), ev(1, "recall", 250), ev(1, "recall", 100, h=22)])
check("an extra the same day doesn't count toward the bar", st["under_streak"] == 1)
st = reps.rep_state([ev(0, "learn", 200), ev(1, "recall", 250), ev(2, "recall", 240)])
check("under five on two days: made, and it spaces out", reps.core_status(st) == "under" and st["due"] > D + dt.timedelta(days=3), st["due"])
st = reps.rep_state([ev(0, "learn", 200), ev(1, "recall", 250), ev(2, "recall", 240), ev(st["due"].toordinal() - D.toordinal(), "recall", 360)])
check("over five after it was made: slipping, and daily again", reps.core_status(st) == "slipping" and (st["due"] - st["last"]).days == 1, st)
st = reps.rep_state([ev(0, "learn", 200), ev(1, "recall", 400), ev(2, "recall", 290)])
check("over five resets the run", st["under_streak"] == 1 and reps.core_status(st) == "building")
check("a core rep's target is NeetCode's bar", reps.target_seconds(reps.catalog()["by_id"]["grid-bfs"], 1.4) == 300)
check("a variant of a core rep shares it", all(reps.target_seconds(v, 1.0) == 300 for v in reps.catalog()["by_id"]["binary-search"]["variants"]))
base = reps.catalog()["by_id"]["binary-search"]
evs = [dict(e, id="binary-search") for e in [ev(0, "learn", 200), ev(1, "recall", 250)]]
check("before it's made, a recall is the plain version", reps.face(base, "recall", evs) is base)
evs += [ev(2, "recall", 240)]
check("once it's made, the variants bend it", reps.face(base, "recall", evs) is not base)
b = reps.build(D, [])
check("with no reps yet, the first core rep comes in by itself",
      any(q["id"] == reps.CORE[0] and q["mode"] == "learn" for q in b["queue"] + b["later"]), [q["id"] for q in b["queue"]])
check("and only one core rep a day", sum(1 for q in b["queue"] + b["later"] if q.get("core") and q["mode"] == "learn") == 1)
evs3 = [{"at": at(-3), "kind": "rep", "deck": "blocks", "id": r, "mode": "learn", "ok": True, "seconds": 200}
        for r in reps.CORE[:3]]
b = reps.build(D, evs3)
check("no new core rep while three are on the go", not any(q.get("core") and q["mode"] == "learn" for q in b["queue"] + b["later"]))
check("and the three are due every day", all(any(q["id"] == r for q in b["queue"] + b["later"]) for r in reps.CORE[:3]))
write([[day(-1), "clone-graph", "Clone Graph", "fail", "30", PAIR(4)]])
b = reps.build(D, [])
core_new = [q["id"] for q in b["queue"] + b["later"] if q.get("core") and q["mode"] == "learn"]
check("a core block a problem pulled in takes the day's core slot", len(core_new) == 1 and core_new[0] != reps.CORE[0], core_new)

# 9. Twins: the same problem done the other way (DFS, BFS). In as soon as the rep it twins is learned, whatever the
#    core lane's room; right after it; in the day's reps or out of them together; daily until under five, like any core.
write([])
cat = reps.catalog()
check("a twin is core and listed right after the rep it twins",
      cat["core"].index("grid-flood-bfs") == cat["core"].index("grid-dfs") + 1 and reps.is_core(cat["by_id"]["grid-flood-bfs"])
      and reps.target_seconds(cat["by_id"]["graph-build-bfs"], 1.4) == 300, cat["core"])
lv = lambda n, rid, mode="learn", secs=200: {"at": at(n), "kind": "rep", "deck": "blocks", "id": rid,  # noqa: E731
                                             "mode": mode, "ok": True, "seconds": secs}
b = reps.build(D, [])
check("no twin before the rep it twins is learned", not any(q.get("twin_of") for q in b["queue"] + b["later"]))
evs3 = [lv(-3, r) for r in ("tree-depth", "grid-dfs", "graph-build")]  # three on the go: the core lane is full
b = reps.build(D, evs3)
ids = [q["id"] for q in b["queue"] + b["later"]]
new_core = sorted(q["id"] for q in b["queue"] + b["later"] if q.get("core") and q["mode"] == "learn")
check("a twin comes in once its rep is learned, even with three on the go, and nothing else does",
      new_core == ["graph-build-bfs", "grid-flood-bfs"], new_core)
modes = [q["mode"] for q in b["queue"] + b["later"]]
check("a new twin waits behind every due recall (it isn't pulled up to its rep)",
      ids.index("grid-flood-bfs") > max(i for i, m in enumerate(modes) if m == "recall"), list(zip(ids, modes)))
check("its reason is its twin", any(a["what"].startswith(cat["by_id"]["grid-flood-bfs"]["title"]) and "other way" in a["why"]
                                    for a in b["adaptations"]), b["adaptations"])
rows = [r["id"] for r in b["core"]["rows"]]
check("the core card lists the twins under their reps", rows.index("grid-flood-bfs") == rows.index("grid-dfs") + 1
      and b["core"]["total"] == b["core"]["algorithms"] + 2, rows)
b = reps.build(D, evs3 + [lv(-1, "grid-flood-bfs"), lv(-1, "graph-build-bfs")])
ids = [q["id"] for q in b["queue"] + b["later"]]
check("a twin learned yesterday is due today, like any core rep",
      any(q["id"] == "grid-flood-bfs" and q["mode"] == "recall" for q in b["queue"] + b["later"]))
check("a due twin comes right after the rep it twins",
      ids.index("grid-flood-bfs") == ids.index("grid-dfs") + 1 and ids.index("graph-build-bfs") == ids.index("graph-build") + 1, ids)
place = {**{q["id"]: "today" for q in b["queue"]}, **{q["id"]: "later" for q in b["later"]}}
check("and goes where its rep goes, in today's reps or saved for tomorrow",
      place["grid-flood-bfs"] == place["grid-dfs"] and place["graph-build-bfs"] == place["graph-build"], place)
old_caps = dict(reps.NEW_PER_DAY)
reps.NEW_PER_DAY.update(blocks=1)
write([[day(-1), "course-schedule", "Course Schedule", "fail", "40", PAIR(5)]])
b = reps.build(D, evs3 + [lv(0, "grid-flood-bfs")])
check("learning a twin today doesn't use up the day's room for new blocks",
      any(q["deck"] == "blocks" and q["mode"] == "learn" and q.get("routed") and not q.get("twin_of")
          for q in b["queue"] + b["later"]), [q["id"] for q in b["queue"] + b["later"]])
reps.NEW_PER_DAY.update(old_caps)
write([])
c = reps.card("grid-flood-bfs", "learn")
dfs_lines = c["twin"]["reference"].splitlines()
check("a twin's card has the other version, with what changes marked (the code, not the docstring)",
      c["twin"]["id"] == "grid-dfs" and c["twin_of"] == "grid-dfs"
      and any("dfs(r + 1, c)" in dfs_lines[i] for i in c["twin"]["changed"])
      and not any('"""' in dfs_lines[i] for i in c["twin"]["changed"]), c["twin"])
check("the rep it twins doesn't show it: that would be the answer to the next rep", reps.card("grid-dfs", "recall")["twin"] is None)
check("a variant has no twin: it's another problem", reps.card("grid-dfs--max-area", "recall")["twin"] is None)

# ---- 10. what a mock round changed (scripts/lessons.py): its reps, its problem again, then its next ----
print("== lessons")
lessons = load("lessons")
RID = f"{day(-1)}-154124-coding-acme"
(TMP / "mocks" / RID).mkdir(parents=True)
LESSON = {"kind": "lesson", "at": f"{day(-1)}T15:41:24", "round": RID, "label": "your Acme coding round",
          "verdict": "Lean no hire", "topic": "Longest run under a limit", "summary": "s",
          "reps": [{"id": "sliding-window", "why": "You wrote `for i in range(nums)`."}], "new_reps": [],
          "again": {"how": "lean no hire in the round"}, "next": [{"slug": "minimum-size-subarray-sum", "why": "w"}]}
(TMP / "lessons.jsonl").write_text(json.dumps(LESSON) + "\n")
s0, s1 = loop.state(D - dt.timedelta(days=1)), state(0)
rounds = lambda xs: [a for a in xs if a.get("round") or (a.get("problem") or {}).get("round")]  # noqa: E731
check("a round's problem is back the day after it, not the same day",
      [p["title"] for p in s0["tomorrow"] if p.get("round")] == ["Longest run under a limit, from your Acme coding round"]
      and not rounds(s0["again"]) and len(rounds(s1["again"])) == 1 and rounds(s1["again"])[0]["fresh"], rounds(s1["again"]))
check("its next waits until the redo holds", not any(n["problem"]["slug"] == "minimum-size-subarray-sum" for n in s1["next"]))
lv2 = lambda when, rid: {"at": when, "kind": "rep", "deck": "blocks", "id": rid, "mode": "learn", "ok": True, "seconds": 200}  # noqa: E731
pulled = lambda b, rid: any(q["id"] == rid and (q.get("routed") or {}).get("source") == "round" for q in b["queue"] + b["later"])  # noqa: E731
check("a rep the round asked for comes in, saying so", pulled(reps.build(D, []), "sliding-window"))
check("doing it that morning, before the round, doesn't answer it",
      pulled(reps.build(D, [lv2(f"{day(-1)}T09:00:00-05:00", "sliding-window")]), "sliding-window"))
check("doing it after the round does", not pulled(reps.build(D, [lv2(f"{day(-1)}T16:30:00-05:00", "sliding-window")]), "sliding-window"))
pr = TMP / "mocks" / RID / "practice"
pr.mkdir()
attempt = lambda name, start, statuses, when, peeked=False: (pr / f"{name}.json").write_text(json.dumps(  # noqa: E731
    {"at": when, "seconds": 600, "start": start, "peeked": peeked,
     "result": {"requirements": [{"requirement": str(i), "status": x} for i, x in enumerate(statuses)]}}))
attempt("a", "mine", ["met", "met"], f"{day(0)}T08:00:00")
check("a redo from their round's own code doesn't count", len(rounds(state(0)["again"])) == 1)
attempt("b", "blank", ["met", "missed"], f"{day(0)}T09:00:00")
s1 = state(0)
check("a blank redo that misses a requirement: done today, back tomorrow",
      any(d.get("problem", {}).get("round") and not d["ok"] for d in s1["done"])
      and any(p.get("round") for p in s1["tomorrow"]) and not rounds(s1["again"]))
attempt("c", "blank", ["met", "met"], f"{day(1)}T09:00:00")
s2 = state(1)
check("a blank redo that meets them all: it held, and its next opens with the round as its reason",
      any(d.get("problem", {}).get("round") and d["ok"] for d in s2["done"])
      and any(n["problem"]["slug"] == "minimum-size-subarray-sum" and n["after"].get("round") == RID for n in s2["next"]), s2["next"])
check("and it's gone the day after", not rounds(state(2)["again"]) and not any(p.get("round") for p in state(2)["tomorrow"]))
attempt("d", "blank", ["missed"], f"{day(3)}T09:00:00")
check("once it held, later practice is just practice: it doesn't come back",
      not any(p.get("round") for p in state(3)["tomorrow"]) and not any(x.get("problem", {}).get("round") for x in state(3)["done"]))
clear = lambda: [f.unlink() for f in pr.iterdir()]  # noqa: E731
clear()
attempt("a", "blank", ["met", "met"], f"{day(-1)}T17:00:00")
check("a held redo the same day as the round doesn't count: it's owed the next day",
      len(rounds(state(0)["again"])) == 1 and lessons.again_state(lessons.lessons()[RID], D)["cleared_at"] is None)
clear()
attempt("a", "blank", ["met", "missed"], f"{day(0)}T09:00:00")
attempt("b", "blank", ["met", "met"], f"{day(0)}T09:30:00")
s1 = state(0)
check("the day's first try is its verdict: fixing it after the check's feedback isn't the redo",
      lessons.again_state(lessons.lessons()[RID], D)["cleared_at"] is None and any(p.get("round") for p in s1["tomorrow"])
      and not any(n["problem"]["slug"] == "minimum-size-subarray-sum" for n in s1["next"]))
clear()
attempt("a", "blank", ["met", "met"], f"{day(0)}T09:00:00", peeked=True)
check("a try with the answer key open doesn't hold", lessons.again_state(lessons.lessons()[RID], D)["cleared_at"] is None)
clear()
attempt("a", "carried", ["met", "met"], f"{day(0)}T09:00:00")
check("nor does one from a draft started another day", lessons.again_state(lessons.lessons()[RID], D)["cleared_at"] is None
      and len(rounds(state(0)["again"])) == 1)
clear()
lessons.append({"kind": "drop", "at": f"{day(0)}T10:00:00", "round": RID, "item": "again"})
lessons.append({"kind": "drop", "at": f"{day(0)}T10:00:00", "round": RID, "item": "rep:sliding-window"})
s1 = state(0)
check("taking the again out: no redo, and the next is open at once", not rounds(s1["again"])
      and any(n["problem"]["slug"] == "minimum-size-subarray-sum" for n in s1["next"]))
check("taking a rep out stops its pull", not pulled(reps.build(D, []), "sliding-window"))
lessons.append({"kind": "keep", "at": f"{day(0)}T10:05:00", "round": RID, "item": "again"})
check("putting it back brings the redo back", len(rounds(state(0)["again"])) == 1)
check("a round that cleared the bar doesn't come back", not lessons.needs_again("Hire", True) and lessons.needs_again("Lean hire", True)
      and not lessons.needs_again("No hire", False))
check("a lesson asks nothing after 30 days", not lessons.in_force(D + dt.timedelta(days=31)))
(TMP / "lessons.jsonl").write_text("")

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)

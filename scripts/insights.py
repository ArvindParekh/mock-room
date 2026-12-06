#!/usr/bin/env python3
"""What the room knows about their practice: one picture from every file it keeps, for the Mock Room's You page and
for /prep, which reads it at the start of a session (python3 scripts/insights.py).

It reads, never writes:
  data/log.tsv        every attempt (result, minutes, Pair's note with its hint count)
  data/pair.jsonl     everything Pair said: their questions, the errors it explained, hints, stuck nudges
  data/reps.jsonl     every rep (time, runs, the kinds of error on the way)
  data/activity.jsonl the rest of an attempt: active vs wall minutes, runs, problems left without logging
  data/practice.jsonl the practice stream (and the level it picks at)
  data/mocks.md       mock round verdicts and scores

and returns:
  summary     the last 14 days in a few numbers
  weeks       the last six weeks, one row each, for the trends (new problems, solved without an algorithm hint,
              Pair's error explanations per problem, reps at pace...)
  python      the Python the user keeps reaching for, matched to the rep that drills it (the same `signals:` patterns
              the reps use), most often first
  errors      the kinds of error Pair explained, and whether they're getting rarer
  patterns    patterns that beat them lately, and ones the user has only old solves for
  habits      how the user practices: which days and hours, how much is redoing old solves, problems left unlogged,
              asking for the answer, moments of frustration
  mocks       recent mock round verdicts
  loop        NeetCode's loop (scripts/loop.py): how often a problem that beat them came back while fresh, and stuck
  core        the core algorithms against NeetCode's five-minute bar (scripts/reps.py)
  adapted     every way the room changed itself for them, and why (the reps, the practice level)
  next        what to do next, at most four, each with the reason from their own data

Every number here is meant to be read by them, so each one says what it's made of, and a judgment on too little
data says so instead of judging.

Usage: insights.py           the picture, as short markdown
       insights.py --json    the same as JSON
"""
import argparse
import collections
import datetime as dt
import importlib.util
import json
import os
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
_mods = {}


def mod(name):
    """A sibling script, loaded by path and reloaded when it changes (the server keeps this module for days)."""
    path = HERE / f"{name}.py"
    m = path.stat().st_mtime
    if name not in _mods or _mods[name][0] != m:
        spec = importlib.util.spec_from_file_location(f"insights_{name}", path)
        x = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(ROOT / "mockroom"))  # reps.check imports pyrun from there; harmless otherwise
        spec.loader.exec_module(x)
        _mods[name] = (m, x)
    return _mods[name][1]


PAIR_JOURNAL = Path(os.environ.get("PAIR_JOURNAL") or ROOT / "data" / "pair.jsonl")
MOCKS = Path(os.environ.get("MOCKROOM_MOCKS_LOG") or ROOT / "data" / "mocks.md")
LIMIT = {"Easy": 30, "Medium": 45, "Hard": 60}  # NeetCode's line: past this, study the answer
BAR = {"Easy": 15, "Medium": 25, "Hard": 40}
FRUSTRATED = re.compile(r"\b(fuck\w*|shit\w*|wtf|ugh+|damn\w*)\b|!{3,}|\bn+o{4,}\b", re.I)
# Asking for the whole answer (not a clarifying "just tell me: should it be 0 or 1?").
WANTS_ANSWER = re.compile(r"\b(show (me )?(the )?(code|solution|answer)|give me the (code|solution|answer)|"
                          r"what was i supposed to do|how would neetcode do it)\b", re.I)


def jsonl(path):
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def at_date(stamp):
    try:
        return dt.datetime.fromisoformat(stamp).date()
    except (TypeError, ValueError):
        return None


def at_hour(stamp):
    try:
        return dt.datetime.fromisoformat(stamp).hour
    except (TypeError, ValueError):
        return None


def week_of(d):
    return d - dt.timedelta(days=d.weekday())


def fmt_day(d):
    return f"{d.strftime('%b')} {d.day}"


# ---------- the sources ----------

def load(day):
    practice, reps, activity = mod("practice"), mod("reps"), mod("activity")
    cat = practice.catalog()
    by_log = {practice.log_slug(p): p for p in cat["problems"]}
    rows = practice.today_mod().attempts(practice.today_mod().load_log())
    log = []
    for a in rows:
        p = by_log.get(a["slug"])
        if not p:
            continue
        log.append({**a, "date": dt.date.fromisoformat(a["date"]), "p": p,
                    "minutes": practice._minutes(a.get("minutes"))})
    journal = [dict(e, date=at_date(e.get("at"))) for e in jsonl(PAIR_JOURNAL) if at_date(e.get("at"))]
    rep_evs = [dict(e, date=at_date(e.get("at"))) for e in reps.events() if at_date(e.get("at"))]
    acts = [dict(e, date=at_date(e.get("at"))) for e in activity.events() if at_date(e.get("at"))]
    # Every time a problem beat them (the day's first try, as everywhere): when, and whether it came back while fresh.
    trips, loop_state = [], None
    try:  # the loop is one part of the picture; a half-edited loop.py mustn't take the rest down
        loop, tripped = mod("loop"), practice.today_mod().tripped
        for seq in loop.verdicts(rows, day).values():
            for i, (d, a) in enumerate(seq):
                if tripped(a):
                    nxt = seq[i + 1] if i + 1 < len(seq) else None
                    trips.append({"date": d, "fresh": bool(nxt) and (nxt[0] - d).days <= loop.AGAIN_FRESH_DAYS,
                                  "back": bool(nxt), "stuck": bool(nxt) and not tripped(nxt[1])})
        loop_state = loop.state(day, rows)
    except Exception as e:
        print(f"insights: the loop didn't load ({e!r})", file=sys.stderr)
    return {"practice": practice, "reps": reps, "cat": cat, "log": log, "journal": journal, "rep_evs": rep_evs,
            "acts": acts, "firsts": practice.first_attempts(), "day": day, "trips": trips, "loop": loop_state,
            "reps_build": reps.build(day)}


# ---------- the parts ----------

def summary(s):
    day = s["day"]
    since = day - dt.timedelta(days=13)
    log = [a for a in s["log"] if a["date"] >= since and a["result"] != "seen"]
    reps = [e for e in s["rep_evs"] if e["date"] >= since]
    days = sorted({a["date"] for a in log} | {e["date"] for e in reps} | {e["date"] for e in s["journal"] if e["date"] >= since})
    new = [a for xs in s["firsts"].values() for a in xs if a["new"] and a["date"] >= since]
    minutes = sum(min(a["minutes"] or 0, 180) for a in log) + sum((e.get("seconds") or 0) for e in reps) / 60
    return {"days_active": len(days), "of_days": 14, "attempts": len(log), "problems": len({a["p"]["slug"] for a in log}),
            "new": len(new), "new_solved": sum(1 for a in new if a["help"] in ("alone", "syntax")),
            "reps": len(reps), "minutes": round(minutes), "streak": streak(days, day)}


def streak(days, day):
    ds, d, n = set(days), day, 0
    if d not in ds:
        d -= dt.timedelta(days=1)
    while d in ds:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def weeks(s, n=6):
    """One row per week, oldest first, for the trends. Each value says what it counts."""
    day = s["day"]
    starts = [week_of(day) - dt.timedelta(weeks=i) for i in range(n - 1, -1, -1)]
    news = [a for xs in s["firsts"].values() for a in xs if a["new"]]
    early = s["reps"].early_ats(s["rep_evs"])
    out = []
    for w in starts:
        end = w + dt.timedelta(days=7)
        inw = lambda d: d is not None and w <= d < end  # noqa: E731
        log = [a for a in s["log"] if inw(a["date"]) and a["result"] != "seen"]
        j = [e for e in s["journal"] if inw(e["date"])]
        pair_problems = len({(e.get("slug"), e["date"]) for e in j}) or 0
        reps = [e for e in s["rep_evs"] if inw(e["date"])]
        # Recalls that were due: a same-day redo of a rep just learned is practice, not memory, so it isn't counted.
        recalls = [e for e in reps if e.get("mode") == "recall" and (e.get("id"), e.get("at")) not in early]
        nw = [a for a in news if inw(a["date"])]
        beaten = [t for t in s["trips"] if inw(t["date"])]
        if not out and not log and not j and not reps:
            continue  # weeks before the user started say nothing
        out.append({
            "week": w.isoformat(), "label": fmt_day(w),
            "attempts": len(log),
            "new": len(nw), "new_solved": sum(1 for a in nw if a["help"] in ("alone", "syntax")),
            "redo_share": round(sum(1 for a in log if a["p"]["slug"] not in {x["slug"] for x in nw}) / len(log), 2) if log else None,
            # Pair's error explanations per problem the user used Pair on: the cleanest measure of Python fluency there is.
            "errors_per_problem": round(sum(1 for e in j if e.get("kind") == "error") / pair_problems, 1) if pair_problems else None,
            "asks_per_problem": round(sum(1 for e in j if e.get("kind") == "ask") / pair_problems, 1) if pair_problems else None,
            "hints": sum(1 for e in j if e.get("kind") == "hint"),
            "reps": len(reps), "recalls": len(recalls), "at_pace": sum(1 for e in recalls if e.get("fast")),
            # NeetCode's loop: of the problems that beat them that week, how many the user wrote again within two days.
            "beaten": len(beaten), "again_fresh": sum(1 for t in beaten if t["fresh"]),
            "days": len({a["date"] for a in log} | {e["date"] for e in reps} | {e["date"] for e in j}),
        })
    return out


def journal_text(e):
    """The parts of a Pair entry that are about them (as reps.pair_signals reads them)."""
    parts = [e.get("question") or "", e.get("takeaway") or ""]
    if e.get("kind") in ("error", "wrong"):
        parts.append(" ".join((e.get("answer") or "").split("\n")[:2])[:300])
    return " ".join(parts)


def python_topics(s):
    """The Python the user keeps reaching for: every Pair question or error explanation matched to the rep that drills it,
    counted by distinct days (asking twice in one sitting is one gap; asking again days later is the gap that
    matters), with the rep's state, so the page can say "and here's what's being done about it"."""
    reps = s["reps"]
    rb = reps.build(s["day"], evs=None)
    states = {x["id"]: x for x in rb["decks"]["python"]["reps"]}
    pats = [(r, re.compile(r["signals"], re.I)) for r in s["reps"].catalog()["reps"] if r["deck"] == "python" and r["signals"]]
    hits = collections.defaultdict(list)
    for e in s["journal"]:
        if e.get("kind") not in ("ask", "error", "wrong"):
            continue
        text = journal_text(e)
        for r, rx in pats:
            if rx.search(text):
                hits[r["id"]].append(e)
    out = []
    by_id = s["reps"].catalog()["by_id"]
    for rid, es in hits.items():
        days = sorted({e["date"] for e in es})
        last = max(es, key=lambda e: e.get("at") or "")
        st = states.get(rid, {})
        said = last.get("question") if last.get("kind") == "ask" and last.get("question") else (last.get("takeaway") or last.get("answer") or "")
        out.append({"rep": rid, "title": by_id[rid]["title"], "times": len(es), "days": len(days),
                    "first": days[0].isoformat(), "last": days[-1].isoformat(),
                    "problem": re.sub(r"^\d+\.\s*", "", last.get("title") or last.get("slug") or ""),
                    "said": reps.first_sentence(said, 160), "kind": last.get("kind"),
                    "rep_level": st.get("level", "new"), "rep_due": st.get("due")})
    out.sort(key=lambda x: (-x["days"], -x["times"], x["last"]), reverse=False)
    return out


# What kind of thing went wrong, read from the first lines of Pair's explanation. Words get \b on both sides;
# code in backticks can't (a backtick isn't a word character), so those alternatives stand apart.
ERROR_KINDS = [
    ("Names that don't match", re.compile(r"\b(isn't defined|is not defined|never defined|doesn't exist|you named|"
                                          r"named it|NameError)\b", re.I)),
    ("Wrong type of value", re.compile(r"\b(TypeError|unhashable|not iterable|can't be (a )?dict key|is an int|"
                                       r"is a list|is a string|dict_values|is not callable)\b", re.I)),
    ("Method or attribute that isn't there", re.compile(r"\b(AttributeError|has no attribute|lowercase|lower case)\b"
                                                        r"|\bhave no `", re.I)),
    ("Syntax from another language", re.compile(r"\b(SyntaxError|braces|isn't valid Python|colon|parenthes\w*|"
                                                r"bitwise|semicolon)\b|`\|`|`&`", re.I)),
    ("Index or None on an edge case", re.compile(r"\b(IndexError|out of range|is None|stack is empty|list is empty|"
                                                 r"when both lists are empty)\b|`None`", re.I)),
    ("Scope: local, nonlocal, self", re.compile(r"\b(UnboundLocalError|nonlocal|local variable|through self)\b"
                                                r"|`self\.?`|\bself\.", re.I)),
]


def error_kinds(s):
    """What kind of thing went wrong each time Pair explained an error, by week: is each kind getting rarer?"""
    errs = [e for e in s["journal"] if e.get("kind") == "error"]
    day = s["day"]
    recent_start = day - dt.timedelta(days=6)
    out = []
    for name, rx in ERROR_KINDS:
        es = [e for e in errs if rx.search(" ".join((e.get("answer") or "").split("\n")[:2]))]
        if not es:
            continue
        recent = sum(1 for e in es if e["date"] >= recent_start)
        problems = sorted({re.sub(r"^\d+\.\s*", "", e.get("title") or e.get("slug") or "") for e in es})
        out.append({"kind": name, "times": len(es), "last_7_days": recent, "problems": problems[:6],
                    "last": max(e["date"] for e in es).isoformat()})
    out.sort(key=lambda x: -x["times"])
    total = len(errs)
    return {"total": total, "kinds": out}


def patterns(s):
    practice, reps = s["practice"], s["reps"]
    hist = practice.history()
    mast = practice.mastery(hist, s["day"])
    by_pat = {p["id"]: p for p in s["cat"]["patterns"]}
    hurt = reps.struggles(s["day"])
    blocks = {r["id"]: r for r in reps.catalog()["reps"] if r["deck"] == "blocks"}
    rb = reps.build(s["day"])
    bstate = {x["id"]: x for x in rb["decks"]["blocks"]["reps"]}
    tripped = []
    for pid, (when, title, times) in sorted(hurt.items(), key=lambda kv: (-kv[1][2], kv[1][0])):
        bl = [b for b in blocks.values() if pid in b["patterns"]]
        tripped.append({"pattern": pid, "name": by_pat[pid]["name"] if pid in by_pat else pid, "times": times,
                        "last": when.isoformat(), "problem": title,
                        "blocks": [{"id": b["id"], "title": b["title"], "level": bstate.get(b["id"], {}).get("level", "new")} for b in bl]})
    untested = sorted((by_pat[k]["name"] for k, m in mast.items() if m["level"] == "untested" and by_pat[k].get("tier") == "core"))
    shaky = sorted((by_pat[k]["name"] for k, m in mast.items() if m["level"] == "shaky"))
    return {"tripped": tripped, "untested": untested, "shaky": shaky}


def habits(s):
    day = s["day"]
    since = day - dt.timedelta(days=13)
    log = [a for a in s["log"] if a["date"] >= since and a["result"] != "seen"]
    j = [e for e in s["journal"] if e["date"] >= since]
    # Which hours the user works: Pair entries and reps carry a time of day; the log only a date.
    hours = collections.Counter(h for h in (at_hour(e.get("at")) for e in j + [e for e in s["rep_evs"] if e["date"] >= since]) if h is not None)
    peak = None
    if sum(hours.values()) >= 10:
        best = max(range(24), key=lambda h: sum(hours.get((h + k) % 24, 0) for k in range(3)))
        peak = [best, (best + 3) % 24]
    wd = collections.Counter(d.weekday() for d in {a["date"] for a in log} | {e["date"] for e in j})
    weekdays = {name: wd[i] for i, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]) if wd[i]}
    redo = [a for a in log if a["p"]["slug"] not in {x["slug"] for xs in s["firsts"].values() for x in xs if x["new"]}]
    over = [a for a in log if a["minutes"] is not None and a["minutes"] > LIMIT.get(a["p"]["difficulty"], 45)]
    active_known = {(e.get("slug"), e["date"]) for e in s["acts"] if e.get("kind") == "attempt" and e.get("active")}
    # Pair activity on a problem, on a day, with no log row for it that day: worked on and never logged.
    logged = {(a["p"]["slug"], a["date"]) for a in s["log"]}
    worked = {(e.get("slug"), e["date"]) for e in j if e.get("slug")}
    unlogged = sorted({k for k in worked if k not in logged and k[0] in s["cat"]["by_slug"]}, key=lambda k: k[1])
    left = [e for e in s["acts"] if e.get("kind") == "left" and e["date"] >= since]
    answer = [e for e in j if (e.get("level") == 4) or WANTS_ANSWER.search(e.get("question") or "")]
    frustrated = [e for e in j if FRUSTRATED.search(e.get("question") or "")]
    stuck = [e for e in j if e.get("kind") == "stuck"]
    acts = [e for e in s["acts"] if e.get("kind") == "attempt" and e["date"] >= since and e.get("active") and e.get("wall")]
    idle_share = None
    if acts:
        wall = sum(e.get("wall") or 0 for e in acts)
        act = sum(e.get("active") or 0 for e in acts)
        idle_share = round(1 - act / wall, 2) if wall else None
    return {
        "peak_hours": peak, "weekdays": dict(weekdays),
        "redo_share": round(len(redo) / len(log), 2) if log else None, "attempts": len(log),
        # An attempt with no active minutes in the activity journal was timed by Pair's old clock: the whole time the
        # tab was open.
        "over_limit": [{"problem": a["p"]["title"], "minutes": round(a["minutes"]), "date": a["date"].isoformat(),
                        "difficulty": a["p"]["difficulty"], "wall_clock": (a["p"]["slug"], a["date"]) not in active_known}
                       for a in over],
        "unlogged": [{"problem": s["cat"]["by_slug"][k[0]]["title"], "date": k[1].isoformat()} for k in unlogged][-8:],
        "left": len(left),
        "asked_for_answer": sorted({(re.sub(r"^\d+\.\s*", "", e.get("title") or ""), e["date"].isoformat()) for e in answer},
                                   key=lambda x: x[1]),
        "frustrated": [{"problem": re.sub(r"^\d+\.\s*", "", e.get("title") or ""), "date": e["date"].isoformat()} for e in frustrated],
        "stuck_nudges": len(stuck), "idle_share": idle_share,
    }


def mocks():
    """Mock rounds from data/mocks.md: date, kind, topic, verdict (the re-scored one where there is one)."""
    try:
        text = MOCKS.read_text()
    except OSError:
        return []
    out = []
    for block in re.split(r"\n(?=## )", text):
        m = re.match(r"## (\d{4}-\d{2}-\d{2}) (.+)", block)
        if not m:
            continue
        verdicts = re.findall(r"(?:Verdict|Re-scored[^:]*): ([A-Za-z ]+?)\. Scores: (\{.*?\})", block)
        topic = re.search(r"Problem/topic: (.+)", block)
        fix = re.search(r"Fix first: (.+)", block)
        if not verdicts:
            continue
        verdict, scores = verdicts[-1]
        try:
            scores = json.loads(scores)
        except ValueError:
            scores = {}
        out.append({"date": m.group(1), "kind": m.group(2).split(" (")[0], "topic": topic.group(1) if topic else "",
                    "verdict": verdict.strip(), "scores": scores, "fix": fix.group(1) if fix else ""})
    return out[-6:]


def adapted(s):
    practice = s["practice"]
    out = []
    lv = practice.level_for(day=s["day"])
    out.append({"what": f"Practice level {lv['id']} of 4: {lv['name'].lower()}",
                "why": f"set from your first tries at new problems ({lv['easy_new']} Easy, {lv['medium_new']} Medium); "
                       "it changes at most one level a day"})
    lp = s["loop"]
    if lp and (lp["again"] or lp["next"]):
        out.append({"what": f"{len(lp['again'])} redo{'s' if len(lp['again']) != 1 else ''} and {len(lp['next'])} "
                            f"variation{'s' if len(lp['next']) != 1 else ''} before new problems today",
                    "why": "a problem you didn't solve alone comes back the next day, from blank; once you solve it alone, "
                           "a variation follows"
                           + (f". {lp['again_more']} older redos wait, a couple a day" if lp["again_more"] else "")})
    # What their rounds changed (scripts/lessons.py): each scored round's lesson, newest first, while it's in force.
    try:
        for l in mod("lessons").in_force(s["day"])[:5]:
            parts = [x for x in l["reps"] + l["new_reps"] if not x["dropped"]]
            written = sum(1 for x in l["new_reps"] if not x["dropped"])
            bits = ([f"{len(parts)} rep{'s' if len(parts) != 1 else ''} pulled in" + (f" ({written} written for it)" if written else "")] if parts else []) \
                + (["its problem to redo from blank"] if l.get("again") and not l["again"]["dropped"] else []) \
                + ([f"{sum(1 for x in l['next'] if not x['dropped'])} variations after"] if any(not x["dropped"] for x in l["next"]) else [])
            if bits:
                out.append({"what": f"after {l.get('label')} ({l['at_dt']:%b} {l['at_dt'].day}"
                                    + (f", {str(l['verdict']).lower()}" if l.get("verdict") else "") + "): "
                                    + ", ".join(bits), "why": (l.get("summary") or "").rstrip(".")})
    except Exception as e:  # a half-written lessons file: the rest of the page still loads
        print(f"insights: lessons: {e!r}", file=sys.stderr)
    out += s["reps_build"]["adaptations"]
    return out


def loop_part(s):
    """The loop's record over 30 days, and what it has for today."""
    lp = s["loop"]
    if not lp:
        return None
    return {"stats": lp["stats"], "again": len(lp["again"]), "again_total": lp["again_total"], "next": len(lp["next"]),
            "tomorrow": [p["title"] for p in lp["tomorrow"]],
            "today": [{"title": a["problem"]["title"], "fresh": a["fresh"], "tripped_on": a["tripped_on"], "how": a["how"]}
                      for a in lp["again"]],
            "nexts": [{"title": n["problem"]["title"], "after": n["after"]["title"]} for n in lp["next"]]}


def core_part(s):
    c = s["reps_build"]["core"]
    return {"under": c["under"], "building": c["building"], "new": c["new"], "total": c["total"], "bar": c["bar"],
            "rows": [{"title": r["title"], "status": r["status"], "best": r["best"],
                      "recalls": sum(1 for t in r["times"] if t["mode"] == "recall" and not t["early"])}
                     for r in c["rows"]]}


def next_steps(s, summ, wk, py, hab, pat, bm, lp=None, core=None):
    """What to do next: at most four, the most useful first, each with the reason from their data. The order is
    NeetCode's: what beat you yesterday, again; the core under five minutes; then new problems."""
    out = []
    m = bm["medium"]
    if lp and lp["again"]:
        st = lp["stats"]
        first = lp["today"][0]
        when = dt.date.fromisoformat(first["tripped_on"])
        out.append({"title": f"Redo {first['title']}", "link": "#/today",
                    "why": f"Not solved alone {'yesterday' if (s['day'] - when).days == 1 else 'on ' + fmt_day(when)}. From blank, about 15 min."
                           + (f" {lp['again'] - 1} more redo{'s' if lp['again'] != 2 else ''} today." if lp["again"] > 1 else "")})
    if lp and lp["next"] and len(out) < 4:
        n = lp["nexts"][0]
        out.append({"title": f"Then {n['title']}", "link": "#/today",
                    "why": f"A variation on {n['after']}, which you solved alone on the retry."})
    if core and core["under"] < core["total"]:
        building = [r["title"] for r in core["rows"] if r["status"] in ("building", "slipping")]
        out.append({"title": "Get the core under 5 minutes", "link": "#/reps",
                    "why": f"{core['under']} of {core['total']} there."
                           + (f" In progress: {', '.join(building[:3])}." if building else "")})
    if m["tried"] < 5:
        out.append({"title": "Try new problems in Practice", "link": "#/problems",
                    "why": f"{m['tried']} of 5 new Mediums tried: the 25-minute check needs 5 before it means much."})
    # (Redos as such aren't the problem: NeetCode's own method is redoing what just beat you. The share of old
    # re-solves is in the habits; the agains above are the redos worth doing first.)
    top = [x for x in py if x["rep_level"] != "fluent" and x["days"] >= 2][:3]
    if top:
        names = "; ".join(f"{x['title']} ({x['days']} days)" for x in top)
        out.append({"title": "Do the Python reps", "link": "#/reps",
                    "why": f"Keeps coming up in Pair: {names}. About a minute each."})
    if pat["tripped"]:
        t = pat["tripped"][0]
        out.append({"title": f"Drill {t['name']} in Reps", "link": "#/reps",
                    "why": f"Not solved alone {t['times']} time{'s' if t['times'] != 1 else ''} in the last 30 days, "
                           f"last on {t['problem']} ({fmt_day(dt.date.fromisoformat(t['last']))})."})
    if len(hab["asked_for_answer"]) >= 2 or len({x["problem"] for x in hab["frustrated"]}) >= 2:
        out.append({"title": "Study the answer sooner", "link": None,
                    "why": "At 45 to 60 minutes, read the solution. Retype it from blank the next day."})
    if summ["days_active"] < 7 and summ["attempts"]:
        out.append({"title": "A little every day", "link": "#/today",
                    "why": f"Practiced on {summ['days_active']} of the last 14 days. One or two problems a day is enough."})
    return out[:4]


def profile(day=None):
    day = day or dt.date.today()
    s = load(day)
    summ = summary(s)
    wk = weeks(s)
    py = python_topics(s)
    hab = habits(s)
    pat = patterns(s)
    bm = s["practice"].benchmark()
    lp, core = loop_part(s), core_part(s)
    return {"date": day.isoformat(), "summary": summ, "weeks": wk, "python": py, "errors": error_kinds(s),
            "patterns": pat, "habits": hab, "mocks": mocks(), "benchmark": bm, "loop": lp, "core": core,
            "level": s["practice"].level_for(day=day), "adapted": adapted(s),
            "next": next_steps(s, summ, wk, py, hab, pat, bm, lp, core)}


# ---------- as text, for /prep ----------

def markdown(p):
    s, h, bm = p["summary"], p["habits"], p["benchmark"]["medium"]
    out = [f"# Your progress ({p['date']})", ""]
    out.append(f"Last 14 days: active on {s['days_active']} days, {s['attempts']} attempts on {s['problems']} problems, "
               f"{s['new']} new ({s['new_solved']} solved without an algorithm hint), {s['reps']} reps, "
               f"about {s['minutes']} minutes. Streak: {s['streak']} days.")
    out.append(f"New Mediums solved in 25 min without an algorithm hint: {bm['made']} of {bm['tried']}"
               + (" (too few to judge)" if bm["tried"] < 5 else "") + f". Practice level {p['level']['id']}: {p['level']['name']}.")
    out += ["", "## Next"] + [f"- **{x['title']}.** {x['why']}" for x in p["next"]]
    lp, core = p.get("loop"), p.get("core")
    if lp:
        st = lp["stats"]
        out += ["", f"## Repetition (last {st['days']} days)"]
        out.append(f"- Not solved alone {st['beaten']} times. Redone within 2 days: {st['fresh']}; later: {st['later']}; "
                   f"not yet: {st['waiting']}. Of those redone, {st['stuck']} solved alone, {st['beat_again']} missed again.")
        for a in lp["today"]:
            out.append(f"- Redo today: {a['title']} ({a['how']}, {a['tripped_on']}; "
                       f"{'fresh' if a['fresh'] else 're-read the solution first'})")
        if lp["again_total"] > lp["again"]:
            out.append(f"- {lp['again_total'] - lp['again']} older redos waiting, a couple a day")
        for n in lp["nexts"]:
            out.append(f"- Variation: {n['title']} (after {n['after']})")
        if lp["tomorrow"]:
            out.append(f"- Back tomorrow: {', '.join(lp['tomorrow'])}")
    if core:
        out += ["", f"## The core ({core['under']} of {core['total']} under 5 minutes from blank)"]
        on = [r for r in core["rows"] if r["status"] != "new"]
        out.append("- " + ("; ".join(f"{r['title']}: {r['status']}" + (f", best {r['best'] // 60}:{r['best'] % 60:02d}"
                                                                          if r["best"] is not None else "") for r in on)
                           if on else "none started yet") + f". Not started: {core['new']}.")
    out += ["", "## Trends by week (oldest first)",
            "| week | attempts | new | new solved | Pair errors per problem | due reps in time | missed, redone in 2 days |",
            "|---|---|---|---|---|---|---|"]
    for w in p["weeks"]:
        out.append(f"| {w['label']} | {w['attempts']} | {w['new']} | {w['new_solved']} | "
                   f"{'-' if w['errors_per_problem'] is None else w['errors_per_problem']} | {w['at_pace']} of {w['recalls']} | "
                   f"{w['again_fresh']} of {w['beaten']} |")
    if p["python"]:
        out += ["", "## Python you keep asking Pair about"]
        for x in p["python"][:8]:
            out.append(f"- {x['title']} ({x['days']} days, last {x['last']}, on {x['problem']}); rep: {x['rep_level']}")
    if p["errors"]["kinds"]:
        out += ["", f"## Errors Pair explained ({p['errors']['total']} total)"]
        for k in p["errors"]["kinds"]:
            out.append(f"- {k['kind']}: {k['times']} ({k['last_7_days']} in the last 7 days), e.g. {', '.join(k['problems'][:3])}")
    if p["patterns"]["tripped"]:
        out += ["", "## Patterns not solved alone (last 30 days)"]
        for t in p["patterns"]["tripped"][:8]:
            out.append(f"- {t['name']}: {t['times']}x, last {t['problem']} ({t['last']}); reps: "
                       + (", ".join(f"{b['title']} ({b['level']})" for b in t["blocks"]) or "none"))
    if p["patterns"]["untested"]:
        out.append(f"- Untested here (only old solves): {', '.join(p['patterns']['untested'])}")
    out += ["", "## How you practice"]
    if h["peak_hours"]:
        out.append(f"- Most work between {h['peak_hours'][0]}:00 and {h['peak_hours'][1]}:00.")
    if h["redo_share"] is not None:
        out.append(f"- {round(h['redo_share'] * 100)}% of attempts in 14 days redid an old solve.")
    if h["over_limit"]:
        out.append("- Past the time limit (Easy 30, Medium 45, Hard 60 min): " + ", ".join(
            f"{x['problem']} ({x['minutes']} min{', tab open' if x['wall_clock'] else ''})" for x in h["over_limit"][-4:])
            + " (\"tab open\": old timer, counted idle time)")
    if h["unlogged"]:
        out.append("- Worked on with Pair and never logged: " + ", ".join(f"{x['problem']} ({x['date']})" for x in h["unlogged"][-4:]))
    if h["asked_for_answer"]:
        out.append(f"- Asked Pair for the full solution on {len(h['asked_for_answer'])} problems: "
                   + ", ".join(sorted({p for p, _ in h["asked_for_answer"]})) + ".")
    if h["frustrated"]:
        out.append("- Frustrated in Pair: " + ", ".join(sorted({x['problem'] for x in h['frustrated']})))
    if p["mocks"]:
        out += ["", "## Mock rounds"] + [f"- {m['date']} {m['kind']}: {m['verdict']} ({m['topic']})" for m in p["mocks"][-4:]]
    out += ["", "## What the app changed for you"] + [f"- {a['what']}: {a['why']}" for a in p["adapted"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    a = ap.parse_args()
    p = profile(dt.date.fromisoformat(a.date) if a.date else None)
    print(json.dumps(p, indent=1, default=str) if a.json else markdown(p))


if __name__ == "__main__":
    main()

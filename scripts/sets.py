#!/usr/bin/env python3
"""One-off sets: practice Claude puts in the Mock Room for one occasion, and takes away after it.

The rest of the room is built to last: the reps have a spaced schedule, Practice has a 525-problem bank, the map has
units. A set is the opposite: "tonight, these six problems", "before the Acme screen, this API task and these three
notes", written for one day or one week, done in order, and then gone. Nothing in a set is scheduled, so it never
touches their reps' boxes, paces or caps.

A set is a folder, reps/sets/<id>/, holding set.md and whatever its items need:

    # Acme screen: the night before              <- the title
    until: 2026-02-10                            <- the last day it shows; the day after, it's removed
    created: 2026-02-09                          <- written by `new`; code tries count from this day
    why: one sentence: what it's for              <- shown under the title

    Any markdown here is the intro, shown on the set's page.

    ## Items                                     <- in the order the user does them
    - code: drill-count                          <- a problem with tests: reps/sets/<id>/drill-count.py, in the rep
                                                    format (reps/README.md), with its statement in a `prompt:` field
    - read: The plan for tomorrow | card.md
                                                 <- a note shown in the room: a path in the set's folder or the repo
    - link: Retake last week's coding round | #/practice/<round folder> | Out loud this time
                                                 <- a place to go: a room route (#/...), a round (?mode=...), or an
                                                    https page; the third part is an optional note

Code items are reps in an unscheduled deck: they open in the rep page (#/rep/<id>) with the problem beside the editor,
run against their tests, and show the answer and its mistakes after. Their ids are global (they share the reps'
namespace), so prefix them with the set's theme. A rep file in a set may carry a `mutants:` list, each item
`old` => `new` (with \\n for a newline): `check` plants each one in the reference and fails unless a test catches it.

State: data/sets.jsonl (SETS_STATE for tests): {at, kind: "mark", set, item, done} when the user ticks off a read or link
item, and {at, kind: "removed", set, title, items} when a set goes, so what the user did survives the folder. Code tries
live with the reps' (data/reps.jsonl).

Usage (this is how Claude spins one up and down):
  sets.py                                   the live sets and how far the user is through each
  sets.py new ID "Title" --until DATE [--why "..."]
                                            make the folder and set.md; then write the items and run check
  sets.py check ID                          every item: code files through reps/check.py and their mutants, read
                                            paths, links, id clashes. Exit 1 on any problem
  sets.py url ID                            the link to send them (mockroom://set/ID: it opens the app's window)
  sets.py remove ID                         take it away now (its record is kept in data/sets.jsonl)
  sets.py sweep                             remove every set past its until date (the Mock Room does this hourly)
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# REPS_DIR (a test's copy of the decks) moves the sets with it; SETS_DIR moves only the sets.
SETS_DIR = Path(os.environ.get("SETS_DIR") or Path(os.environ.get("REPS_DIR") or ROOT / "reps") / "sets")
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))  # the stand-in Claude: never their real file (as reps.py)
STATE = Path(os.environ.get("SETS_STATE") or (Path(tempfile.gettempdir()) / f"sets-test-{os.getpid()}.jsonl"
                                              if _TEST else ROOT / "data" / "sets.jsonl"))
PORT = int(os.environ.get("MOCKROOM_PORT", "8765"))
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
KINDS = ("code", "read", "link")
READABLE = {".md", ".txt", ".py", ".tsv", ".json"}
FIELD = re.compile(r"^(until|created|why):\s*(.*)$")
MUTANT = re.compile(r"^`(.+)`\s*=>\s*`(.*)`$")


class SetError(ValueError):
    pass


def today():
    return dt.date.today()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "item"


# ---------- reading a set ----------

def parse(folder):
    """A set folder as data: {id, title, until, created, why, intro, dir, items}. Raises SetError on anything
    they'd otherwise meet as a broken page."""
    sid = folder.name
    if not ID.fullmatch(sid):
        raise SetError(f"{sid}: a set's id is lowercase words joined by hyphens")
    f = folder / "set.md"
    try:
        lines = f.read_text().splitlines()
    except OSError:
        raise SetError(f"{sid}: no set.md")
    title, fields, intro, items, in_items = None, {}, [], [], False
    for raw in lines:
        line = raw.rstrip()
        if title is None and line.startswith("# "):
            title = line[2:].strip()
            continue
        if re.match(r"^##\s+items\s*$", line, re.I):
            in_items = True
            continue
        if in_items:
            if not line.strip():
                continue
            m = re.match(r"^-\s+(\w+):\s*(.+)$", line)
            if not m:
                raise SetError(f"{sid}: an item line is '- kind: ...', not {line!r}")
            items.append((m.group(1).lower(), m.group(2).strip()))
            continue
        m = FIELD.match(line)
        if m and not intro:
            fields[m.group(1)] = m.group(2).strip()
        else:
            intro.append(raw)
    if not title:
        raise SetError(f"{sid}: set.md needs a '# Title' line")
    try:
        until = dt.date.fromisoformat(fields.get("until", ""))
    except ValueError:
        raise SetError(f"{sid}: 'until: YYYY-MM-DD' is required (the last day it shows)")
    created = None
    if fields.get("created"):
        try:
            created = dt.date.fromisoformat(fields["created"])
        except ValueError:
            raise SetError(f"{sid}: created isn't a date")
    if not items:
        raise SetError(f"{sid}: no items under '## Items'")
    out, seen = [], set()
    for kind, rest in items:
        if kind not in KINDS:
            raise SetError(f"{sid}: unknown item kind {kind!r} (use {', '.join(KINDS)})")
        parts = [p.strip() for p in rest.split(" | ")]
        if kind == "code":
            rid = parts[0]
            path = folder / f"{rid}.py"
            if not path.is_file():
                raise SetError(f"{sid}: code item {rid!r} has no {rid}.py in the set's folder")
            item = {"id": rid, "kind": "code", "path": str(path)}
        elif kind == "read":
            if len(parts) < 2:
                raise SetError(f"{sid}: a read item is 'Title | path'")
            item = {"id": slug(parts[0]), "kind": "read", "title": parts[0], "path": str(resolve_read(folder, parts[1])),
                    "note": parts[2] if len(parts) > 2 else ""}
        else:
            if len(parts) < 2:
                raise SetError(f"{sid}: a link item is 'Title | target [| note]'")
            target = parts[1]
            if not (target.startswith("#/") or target.startswith("?") or target.startswith("https://")):
                raise SetError(f"{sid}: a link goes to a room route (#/...), a round (?mode=...) or an https page")
            item = {"id": slug(parts[0]), "kind": "link", "title": parts[0], "target": target,
                    "note": parts[2] if len(parts) > 2 else ""}
        if item["id"] in seen:
            raise SetError(f"{sid}: two items are called {item['id']!r}")
        seen.add(item["id"])
        out.append(item)
    return {"id": sid, "title": title, "until": until, "created": created, "why": fields.get("why", ""),
            "intro": "\n".join(intro).strip("\n"), "dir": str(folder), "items": out}


def resolve_read(folder, rel):
    """A read item's file: in the set's folder first, then from the repo root. Never outside the repo."""
    for base in (folder, ROOT):
        p = (base / rel).resolve()
        if p.is_file():
            if ROOT not in p.parents and SETS_DIR.resolve() not in p.parents:
                raise SetError(f"{rel}: a read item must be inside the app's folder")
            if p.suffix not in READABLE:
                raise SetError(f"{rel}: a read item is a text file ({', '.join(sorted(READABLE))})")
            return p
    raise SetError(f"{folder.name}: read item {rel!r} isn't a file in the set's folder or the repo")


def all_sets():
    """Every set folder: (sets, broken), broken being [(id, why)]. Sorted by until, then id."""
    good, broken = [], []
    if not SETS_DIR.is_dir():
        return good, broken
    for d in sorted(p for p in SETS_DIR.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        try:
            good.append(parse(d))
        except SetError as e:
            broken.append((d.name, str(e)))
    good.sort(key=lambda s: (s["until"], s["id"]))
    return good, broken


def live(day=None):
    day = day or today()
    return [s for s in all_sets()[0] if s["until"] >= day]


def code_files(day=None):
    """[(set id, position, path)] for every code item of every live set: what reps.py loads as the drill deck."""
    return [(s["id"], i, Path(it["path"])) for s in live(day) for i, it in enumerate(s["items"]) if it["kind"] == "code"]


def watch_key(day=None):
    """What reps.py's catalog cache depends on here: the set files and the day (a set expires at midnight)."""
    files = sorted(SETS_DIR.glob("*/*")) if SETS_DIR.is_dir() else []
    stamp = []
    for p in files:
        try:
            stamp.append((str(p), p.stat().st_mtime))
        except OSError:
            pass
    return (str(day or today()), tuple(stamp))


# ---------- their progress ----------

def events():
    try:
        lines = STATE.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def append(ev):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with STATE.open("a") as f:
        f.write(json.dumps(ev) + "\n")


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def marks():
    """{(set, item): done}, the latest mark winning."""
    out = {}
    for e in events():
        if e.get("kind") == "mark":
            out[(e.get("set"), e.get("item"))] = bool(e.get("done"))
    return out


def mark(sid, item, done):
    s = find(sid)
    it = next((x for x in s["items"] if x["id"] == item), None)
    if not it or it["kind"] == "code":
        raise SetError("no such read or link item (code items are done by passing their tests)")
    append({"at": now(), "kind": "mark", "set": sid, "item": item, "done": bool(done)})


def find(sid, day=None):
    s = next((x for x in live(day) if x["id"] == sid), None)
    if not s:
        raise SetError(f"no live set called {sid!r}")
    return s


def _reps():
    spec = importlib.util.spec_from_file_location("reps_for_sets", Path(__file__).resolve().parent / "reps.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def state(reps=None, day=None):
    """The live sets with every item's status, for the page. reps: the reps module (the server passes its own)."""
    reps = reps or _reps()
    day = day or today()
    good, broken = all_sets()
    cat = reps.catalog()
    evs = reps.events()
    m = marks()
    out = []
    for s in good:
        if s["until"] < day:
            continue
        items = []
        for it in s["items"]:
            row = {"id": it["id"], "kind": it["kind"]}
            if it["kind"] == "code":
                r = cat["by_id"].get(it["id"])
                if not r:
                    why = next((b for f, b in cat["broken"] if f.endswith(f"/{it['id']}.py")), "it didn't load")
                    row.update(title=it["id"], broken=why, status="broken")
                else:
                    tries = [{"ok": bool(e.get("ok")), "seconds": e.get("seconds"), "at": e.get("at")}
                             for e in sorted(evs, key=lambda e: e.get("at") or "")
                             if e.get("id") == it["id"] and (not s["created"] or reps.local_date(e.get("at")) >= s["created"])]
                    passed = [t["seconds"] for t in tries if t["ok"] and t["seconds"] is not None]
                    row.update(title=r["title"], minutes=r["minutes"], target=reps.target_seconds(r, 1.0),
                               tries=len(tries), best=min(passed) if passed else None,
                               status="passed" if any(t["ok"] for t in tries) else "shown" if tries else "todo")
            else:
                row.update(title=it["title"], note=it.get("note", ""),
                           status="done" if m.get((s["id"], it["id"])) else "todo")
                if it["kind"] == "link":
                    row["target"] = it["target"]
            items.append(row)
        finished = sum(1 for x in items if x["status"] in ("passed", "done"))
        out.append({"id": s["id"], "title": s["title"], "why": s["why"], "intro": s["intro"],
                    "until": s["until"].isoformat(), "items": items, "finished": finished, "total": len(items)})
    return {"date": day.isoformat(), "sets": out, "broken": broken}


def read(sid, item):
    s = find(sid)
    it = next((x for x in s["items"] if x["id"] == item and x["kind"] == "read"), None)
    if not it:
        raise SetError("no such read item")
    p = Path(it["path"])
    return {"set": sid, "id": item, "title": it["title"], "note": it.get("note", ""),
            "path": str(p.relative_to(ROOT)) if ROOT in p.parents else p.name,
            "text": p.read_text(), "markdown": p.suffix == ".md"}


# ---------- spinning up and down ----------

def new(sid, title, until, why=""):
    if not ID.fullmatch(sid):
        raise SetError("a set's id is lowercase words joined by hyphens, like acme-screen")
    d = SETS_DIR / sid
    if d.exists():
        raise SetError(f"{d} already exists")
    d.mkdir(parents=True)
    (d / "set.md").write_text(f"# {title}\nuntil: {until}\ncreated: {today().isoformat()}\n"
                              + (f"why: {why}\n" if why else "") + "\n## Items\n")
    return d


def remove(sid, reason="removed"):
    """Take a set away now. What the user did in it stays: a summary line in data/sets.jsonl, their tries in reps.jsonl."""
    d = SETS_DIR / sid
    if not d.is_dir():
        raise SetError(f"no set folder {sid!r}")
    try:
        st = next(x for x in state(day=dt.date.min)["sets"] if x["id"] == sid)
        summary = [{"id": x["id"], "kind": x["kind"], "status": x["status"], "best": x.get("best")} for x in st["items"]]
        title = st["title"]
    except Exception:  # a broken set still goes; there's just less to record
        summary, title = [], sid
    append({"at": now(), "kind": "removed", "set": sid, "title": title, "why": reason, "items": summary})
    shutil.rmtree(d)


def sweep(day=None):
    """Remove every set past its until date. Returns the ids removed."""
    day = day or today()
    gone = []
    for s in all_sets()[0]:
        if s["until"] < day:
            remove(s["id"], f"expired after {s['until'].isoformat()}")
            gone.append(s["id"])
    return gone


def mutants_of(path):
    """A code file's planted mistakes, from its `mutants:` list: [(old, new)]."""
    rf = _reps().reps_files
    notes = rf.parse_notes(__import__("ast").get_docstring(__import__("ast").parse(path.read_text()), clean=False))
    out = []
    for raw in notes.get("mutants") or []:
        m = MUTANT.match(raw.strip())
        if not m:
            raise SetError(f"{path.name}: a mutant is `old` => `new`, not {raw!r}")
        out.append((m.group(1).replace("\\n", "\n"), m.group(2).replace("\\n", "\n")))
    return out


def check(sid):
    """Everything about one set that could fail in front of them. Returns a list of problems (empty: ready)."""
    d = SETS_DIR / sid
    try:
        s = parse(d)
    except SetError as e:
        return [str(e)]
    problems = []
    if s["until"] < today():
        problems.append(f"until {s['until']} has passed: it won't show")
    reps = _reps()
    taken = {r["id"] for r in reps.catalog()["by_id"].values() if r.get("set") != sid}
    for it in s["items"]:
        if it["kind"] != "code":
            continue
        path = Path(it["path"])
        if it["id"] in taken:
            problems.append(f"{it['id']}: that id is already a rep elsewhere")
        try:
            src = path.read_text()
            muts = mutants_of(path)
            if "prompt:" not in src.split('"""', 2)[1]:
                problems.append(f"{it['id']}: no prompt: field, so the page has no problem statement")
        except (SetError, IndexError, SyntaxError) as e:
            problems.append(f"{it['id']}: {e}")
            continue
        tmp = Path(tempfile.mkdtemp(prefix=f"set-{sid}-"))
        files = []
        head, task = src.split("# --- task ---", 1)
        for n, (old, new_) in enumerate(muts, 1):
            if task.count(old) != 1:
                problems.append(f"{it['id']}: mutant {n}'s text appears {task.count(old)} times in the task, not once")
                continue
            f = tmp / f"{it['id']}--mutant{n}.py"
            f.write_text(head + "# --- task ---" + task.replace(old, new_))
            files.append(f)
        res = subprocess.run([sys.executable, str(ROOT / "reps" / "check.py"), str(path), *map(str, files)],
                             capture_output=True, text=True, timeout=300)
        shutil.rmtree(tmp, ignore_errors=True)
        out = res.stdout + res.stderr
        for line in out.splitlines():
            if "NOT CAUGHT" in line:
                problems.append(f"{it['id']}: a planted mistake passed every test ({line.split(':')[0].strip()})")
        if "RESULT: OK" not in out and not any(it["id"] in p for p in problems):
            problems.append(f"{it['id']}: reps/check.py failed:\n{out[-1500:]}")
        print(f"  {it['id']}: {len(muts)} mutant{'s' if len(muts) != 1 else ''}, "
              + ("ok" if "RESULT: OK" in out else "problems"))
    return problems


def url(sid):
    # mockroom:// opens the Mock Room's own window (automation/mockroom-open.sh handles the scheme), not the browser.
    return f"mockroom://set/{sid}"


# ---------- CLI ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description="One-off sets in the Mock Room.")
    sub = ap.add_subparsers(dest="cmd")
    n = sub.add_parser("new")
    n.add_argument("id")
    n.add_argument("title")
    n.add_argument("--until", required=True)
    n.add_argument("--why", default="")
    for name in ("check", "url", "remove"):
        sub.add_parser(name).add_argument("id")
    sub.add_parser("sweep")
    sub.add_parser("list")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "new":
            dt.date.fromisoformat(a.until)
            d = new(a.id, a.title, a.until, a.why)
            print(f"Made {d}/set.md. Add items under '## Items', write each code item as {d}/<id>.py, then:\n"
                  f"  python3 scripts/sets.py check {a.id}")
        elif a.cmd == "check":
            problems = check(a.id)
            if problems:
                print("Not ready:\n" + "\n".join(f"- {p}" for p in problems))
                return 1
            print(f"Ready: {url(a.id)}")
        elif a.cmd == "url":
            print(url(a.id))
        elif a.cmd == "remove":
            remove(a.id)
            print(f"Removed {a.id}; its record is in {STATE}.")
        elif a.cmd == "sweep":
            gone = sweep()
            print(f"Removed {', '.join(gone)}." if gone else "Nothing past its date.")
        else:
            st = state()
            if not st["sets"]:
                print("No live sets.")
            for s in st["sets"]:
                print(f"{s['title']}  ({s['id']}, until {s['until']}): {s['finished']} of {s['total']} done  {url(s['id'])}")
                for x in s["items"]:
                    extra = f" best {x['best']}s" if x.get("best") is not None else ""
                    print(f"    {x['status']:7} {x['kind']:5} {x['title']}{extra}")
            for sid, why in st["broken"]:
                print(f"BROKEN {sid}: {why}")
    except SetError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

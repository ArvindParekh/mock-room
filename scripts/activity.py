"""The activity journal: what happened during their practice that no other file keeps.

data/log.tsv keeps one row per solve (the result the user chose and the minutes); data/pair.jsonl what Pair said;
data/reps.jsonl each rep. This file keeps the rest of an attempt, so the insights (scripts/insights.py) can tell
"slow" from "the tab was open overnight", and "never logged" from "never tried":

  attempt  {slug, result, wall, active, runs, fails, level, practice}   a problem logged from Pair
  left     {slug, active, runs, fails, accepted, level}                 a problem the user worked on with Pair and left
                                                                         without logging (the user moved to another one)

wall is the minutes the attempt was open, active the minutes the user was at it (Pair stops counting 5 minutes after their
last key, click or scroll), runs their test runs and submissions, fails the ones that didn't pass, level the highest
hint level the user asked for (4 is the full answer). Append-only, one JSON object per line.

ACTIVITY_LOG points a test at a scratch file; a server running the stand-in Claude (tests) gets a throwaway one.
"""
import datetime as dt
import json
import os
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_TEST = bool(os.environ.get("MOCKROOM_CLAUDE"))
PATH = Path(os.environ.get("ACTIVITY_LOG") or (Path(tempfile.gettempdir()) / f"activity-test-{os.getpid()}.jsonl"
                                               if _TEST else ROOT / "data" / "activity.jsonl"))
_LOCK = threading.Lock()


def _int(v, hi=100000):
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError, OverflowError):
        return None
    return max(0, min(hi, n))


def append(kind, **fields):
    """One event, stamped now. Numbers are cleaned (a bad value is dropped, not stored)."""
    ev = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "kind": kind}
    for k, v in fields.items():
        if v is None:
            continue
        if k in ("wall", "active", "runs", "fails", "level"):
            v = _int(v)
            if v is None:
                continue
        ev[k] = v
    with _LOCK:
        PATH.parent.mkdir(parents=True, exist_ok=True)
        with PATH.open("a") as f:
            f.write(json.dumps(ev) + "\n")
    return ev


def events():
    try:
        lines = PATH.read_text().splitlines()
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

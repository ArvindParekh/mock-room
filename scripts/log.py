#!/usr/bin/env python3
"""Record one attempt so today.py can schedule the next review.

Usage: log.py <name or slug fragment> <cold|hint|fail|recall|seen> [minutes] [note...]
  cold = solved without help, hint = needed a nudge or peeked, fail = couldn't get it or watched the solution.
  recall = passed the 2-minute recall check on an old solve. seen = solved before this system (import only).
"""
RESULTS = ("cold", "hint", "fail", "recall", "seen")
import csv
import datetime as dt
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "problems.tsv"
# PREP_LOG points a test run at a scratch copy, so test solves never land in their real log.
LOG = Path(os.environ.get("PREP_LOG") or ROOT / "data" / "log.tsv")
FIELDS = ["date", "slug", "name", "result", "minutes", "note"]


def find(query, bank):
    q = query.lower()
    exact = [p for p in bank if q in (p["name"].lower(), p["neetcode_slug"], p["leetcode_slug"])]
    if exact:
        return exact
    return [p for p in bank if q in p["name"].lower() or q in p["neetcode_slug"]]


def record(p, result, minutes="", note=""):
    """Append one attempt for bank row p. Returns the row written."""
    if result not in RESULTS:
        raise ValueError(f"Result must be one of {', '.join(RESULTS)}.")
    row = {"date": dt.date.today().isoformat(), "slug": p["neetcode_slug"], "name": p["name"],
           "result": result, "minutes": minutes, "note": note}
    new_file = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        if new_file:
            w.writeheader()
        w.writerow(row)
    return row


def unrecord(row):
    """Remove row again if it is still the log's last line (an undo). Returns whether it was removed."""
    if not LOG.exists():
        return False
    # newline="" keeps the file's own line endings (csv writes \r\n), so an undo leaves every other byte alone.
    with LOG.open(newline="") as f:
        lines = f.readlines()
    last = next(csv.DictReader([lines[0], lines[-1]], delimiter="\t")) if len(lines) > 1 else None
    if not last or any(last.get(k, "") != str(row.get(k, "")) for k in FIELDS):
        return False
    tmp = LOG.with_suffix(".tmp")
    with tmp.open("w", newline="") as f:
        f.writelines(lines[:-1])
    tmp.replace(LOG)
    return True


def main():
    if len(sys.argv) < 3 or sys.argv[2] not in RESULTS:
        sys.exit(__doc__)
    with BANK.open() as f:
        bank = list(csv.DictReader(f, delimiter="\t"))
    matches = find(sys.argv[1], bank)
    if len(matches) != 1:
        names = ", ".join(p["name"] for p in matches[:8]) or "nothing"
        sys.exit(f"'{sys.argv[1]}' matched {len(matches)} problems ({names}). Be more specific.")
    p = matches[0]
    row = record(p, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "", " ".join(sys.argv[4:]))
    print(f"Logged {p['name']}: {row['result']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Import NeetCode's own solved list as `seen` attempts, so they get recall checks instead of counting as new.

NeetCode keeps progress in the browser's localStorage, key "completed-problem-list": {category: [leetcode urls]}.
Get it from Chrome on neetcode.io: open DevTools > Console, run  copy(localStorage.getItem('completed-problem-list'))
then save the clipboard to a file.

Usage: import_neetcode.py <file.json>    (or pipe the JSON on stdin)
Problems already in the log are left alone, so re-running is safe.
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "problems.tsv"
LOG = ROOT / "data" / "log.tsv"
FIELDS = ["date", "slug", "name", "result", "minutes", "note"]


def leetcode_slug(url):
    return url.rstrip("/").split("/problems/")[-1].split("/")[0]


def main():
    raw = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else sys.stdin.read()
    solved = {leetcode_slug(u) for urls in json.loads(raw).values() for u in urls}

    with BANK.open() as f:
        by_lc = {p["leetcode_slug"]: p for p in csv.DictReader(f, delimiter="\t")}
    logged = set()
    if LOG.exists():
        with LOG.open() as f:
            logged = {row["slug"] for row in csv.DictReader(f, delimiter="\t")}

    today = dt.date.today().isoformat()
    added, outside_bank = [], sorted(s for s in solved if s not in by_lc)
    new_file = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        if new_file:
            w.writeheader()
        for slug in sorted(solved):
            p = by_lc.get(slug)
            if p and p["neetcode_slug"] not in logged:
                w.writerow({"date": today, "slug": p["neetcode_slug"], "name": p["name"], "result": "seen",
                            "minutes": "", "note": "imported from NeetCode's solved list"})
                added.append(p["name"])

    print(f"{len(solved)} solved on NeetCode, {len(added)} newly logged as seen.")
    for name in added:
        print(f"  + {name}")
    if outside_bank:
        print(f"{len(outside_bank)} solved problems aren't in the NeetCode 250 bank (kept out): {', '.join(outside_bank)}")


if __name__ == "__main__":
    main()

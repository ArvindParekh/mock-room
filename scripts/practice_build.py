#!/usr/bin/env python3
"""Build the practice bank (data/practice.json) from the hand curation and public interview data.

What goes in:
  research/practice/curation.tsv   the NeetCode 250, each with its pattern, what it builds on, and its twist
  research/practice/additions.tsv  about 275 more, picked from Grind 169, LeetCode's Top Interview 150 and LeetCode
                                    75, Sean Prashad's patterns list, and the problems companies ask most
  research/practice/patterns.tsv   the 54 patterns, each with the signal that gives it away
  research/practice/*.txt          the lists themselves, for each problem's "appears in"
  a checkout of github.com/liquidslr/leetcode-company-wise-problems (LeetCode's company tags for ~470 companies,
                                    five time windows each) for how often each problem is asked, and where
  Sean Prashad's questions.json     for premium flags

What comes out: data/practice.json, and (with --bank) rows appended to data/problems.tsv for the added problems,
tier "plus", so logging, Pair and the review schedule treat them like any other problem. Existing rows are never
changed; a problem already in the bank is skipped.

Usage: practice_build.py --companies DIR --patterns-json FILE [--bank]
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "research" / "practice"
BANK = ROOT / "data" / "problems.tsv"
OUT = ROOT / "data" / "practice.json"

LISTS = {"grind169": "Grind 169", "top-interview-150": "LeetCode Top Interview 150", "leetcode-75": "LeetCode 75",
         "patterns": "Sean Prashad's LeetCode Patterns"}
# The companies whose tags say the most about their search: US tech that hires new grads.
# Smaller companies' tag lists are a few self-reported problems each, so they count toward breadth but aren't named.
MAJORS = ["Google", "Amazon", "Meta", "Microsoft", "Apple", "Bloomberg", "Uber", "LinkedIn", "Airbnb", "DoorDash",
          "Snowflake", "Nvidia", "Salesforce", "TikTok", "Coinbase", "Robinhood", "Atlassian", "Stripe",
          "Databricks", "Roblox", "Adobe", "Oracle", "Netflix", "Pinterest", "Snap", "Lyft", "Intuit",
          "Capital One", "PayPal", "Palantir Technologies", "OpenAI", "Datadog", "Affirm", "Rippling", "Notion",
          "Scale AI", "Cloudflare", "Reddit", "Spotify", "Citadel", "Two Sigma", "Jane Street", "Visa", "Walmart Labs"]
RECENT = ("Thirty Days", "Three Months", "Six Months")
# LeetCode Premium problems in the NeetCode 150 that NeetCode hosts for free, under its own slug.
FREE_ON_NEETCODE = {"meeting-rooms", "meeting-rooms-ii", "graph-valid-tree", "alien-dictionary", "walls-and-gates",
                    "number-of-connected-components-in-an-undirected-graph", "encode-and-decode-strings"}


def tsv(path):
    """Rows of a hand-edited TSV. A row with the wrong number of fields stops the build: one stray tab once moved a
    category into the premium column without any error."""
    lines = path.read_text().splitlines()
    width = len(lines[0].split("\t"))
    bad = [i + 1 for i, l in enumerate(lines) if l.strip() and len(l.split("\t")) != width]
    if bad:
        raise SystemExit(f"{path.name}: lines {bad[:10]} don't have {width} tab-separated fields")
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def company_tags(root):
    """slug -> {title, difficulty, topics, win: {window: {company: frequency}}} over every company's CSVs."""
    out = {}
    for co in sorted(os.listdir(root)):
        d = Path(root) / co
        if not d.is_dir() or co.startswith("."):
            continue
        for f in d.glob("*.csv"):
            win = re.sub(r"^\d+\.\s*", "", f.stem)
            with f.open(newline="", encoding="utf-8", errors="replace") as fh:
                for r in csv.DictReader(fh):
                    m = re.search(r"/problems/([a-z0-9-]+)", r.get("Link") or "")
                    if not m:
                        continue
                    a = out.setdefault(m.group(1), {"title": r["Title"], "difficulty": (r["Difficulty"] or "").title(),
                                                    "topics": r.get("Topics", ""), "win": {}})
                    try:
                        a["win"].setdefault(win, {})[co] = float(r["Frequency"] or 0)
                    except ValueError:
                        pass
    return out


def asked_raw(tags):
    """How widely and how recently a problem is asked: breadth across all companies, recency, and weight at majors.

    Logs, because Two Sum at 113 companies isn't ten times more useful to practice than a problem at 11.
    """
    if not tags:
        return 0.0
    allc = tags["win"].get("All", {})
    recent = set().union(*(set(tags["win"].get(w, {})) for w in RECENT))
    majors = sum(allc.get(c, 0) for c in MAJORS) / 100
    return math.log1p(len(allc)) + 1.5 * math.log1p(len(recent)) + 1.5 * math.log1p(majors * 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--companies", required=True, help="a checkout of liquidslr/leetcode-company-wise-problems")
    ap.add_argument("--patterns-json", required=True, help="seanprashad/leetcode-patterns src/data/questions.json")
    ap.add_argument("--bank", action="store_true", help="append the added problems to data/problems.tsv")
    args = ap.parse_args()

    tags = company_tags(args.companies)
    sp = json.loads(Path(args.patterns_json).read_text())["data"]
    lists = {k: {l.strip() for l in (SRC / f"{k}.txt").read_text().splitlines() if l.strip()} for k in LISTS if k != "patterns"}
    lists["patterns"] = {q["slug"] for q in sp}
    premium = {q["slug"] for q in sp if q.get("premium")}

    # LeetCode's acceptance rate per problem (fetched from its public problem list; how in research/practice/README.md):
    # within one difficulty it separates the gentle Mediums from the mean ones, which the stream uses to start easy.
    accept = {r["slug"]: float(r["acceptance"]) for r in tsv(SRC / "acceptance.tsv")} if (SRC / "acceptance.tsv").exists() else {}
    patterns = tsv(SRC / "patterns.tsv")
    pcat = {p["id"]: p["category"] for p in patterns}
    # The bank's own rows (the NeetCode 250) say what NeetCode calls a problem; rows this script added (tier plus)
    # come from the curation, so reading them back would make the curation's fixes circular.
    full_bank = {r["leetcode_slug"]: r for r in tsv(BANK)}
    bank = {s: r for s, r in full_bank.items() if r["tier"] != "plus"}
    rows = [dict(r, origin="bank") for r in tsv(SRC / "curation.tsv")] + [dict(r, origin="plus") for r in tsv(SRC / "additions.tsv")]

    known = {r["slug"] for r in rows}
    for r in rows:
        if r["pattern"] not in pcat:
            raise SystemExit(f"{r['slug']}: unknown pattern {r['pattern']!r}")
        missing = [b for b in (r["builds_on"] or "").split(",") if b and b not in known]
        if missing:
            raise SystemExit(f"{r['slug']}: builds on {missing}, which aren't in the bank")
    raw = {r["slug"]: asked_raw(tags.get(r["slug"])) for r in rows}
    order = sorted(raw.values())
    problems = []
    for r in rows:
        s, b, t = r["slug"], bank.get(r["slug"]), tags.get(r["slug"], {"win": {}})
        allc = t["win"].get("All", {})
        recent = set().union(*(set(t["win"].get(w, {})) for w in RECENT))
        # Every major that tags it, in MAJORS order so the household names come first (the page shows a few; the
        # company mode needs them all).
        at = [(c, round(allc[c])) for c in MAJORS if c in allc]
        on = sorted(k for k, v in lists.items() if s in v)
        if b:
            on = sorted(set(on) | {"nc" + b["tier"]} | ({"nc150"} if b["tier"] == "75" else set()))
        prem = s in premium or r.get("premium") == "1"
        problems.append({
            "slug": s, "nc": b["neetcode_slug"] if b else None, "title": b["name"] if b else t.get("title") or s,
            "difficulty": b["difficulty"] if b else t.get("difficulty") or "Medium",
            "category": b["category"] if b else (r.get("category") or pcat[r["pattern"]]),
            "pattern": r["pattern"], "builds_on": [x for x in (r["builds_on"] or "").split(",") if x],
            "twist": r["twist"], "lists": on, "acceptance": accept.get(s),
            # Percentile among the bank, so 90 means "asked more widely than 90% of these problems".
            "asked": round(100 * sum(v <= raw[s] for v in order) / len(order)),
            "companies": len(allc), "recent": len(recent), "at": dict(at),
            "premium": prem and not (b and s in FREE_ON_NEETCODE), "origin": r["origin"],
            # Paywalled on LeetCode but free on NeetCode: the page sends them there (Pair works on both).
            "neetcode_only": bool(b and s in FREE_ON_NEETCODE),
        })

    out = {
        "built": dt.date.today().isoformat(),
        "about": "Built by scripts/practice_build.py; the evidence and choices are in research/practice/README.md.",
        "lists": {**LISTS, "nc75": "Blind 75", "nc150": "NeetCode 150", "nc250": "NeetCode 250"},
        "majors": MAJORS,
        "patterns": patterns,
        "problems": problems,
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(problems)} problems, {len(patterns)} patterns -> {OUT}")

    if args.bank:
        # Rows this script wrote before (tier plus) follow the curation, so a fix there reaches the bank. Every
        # other row is left exactly as it was.
        by_slug = {p["slug"]: p for p in problems}
        lines = BANK.read_text().splitlines(keepends=True)
        changed = 0
        for i, line in enumerate(lines):
            f = line.rstrip("\r\n").split("\t")
            if f[0] == "plus" and f[5] in by_slug:
                p = by_slug[f[5]]
                new = "\t".join(["plus", p["category"], p["title"], p["difficulty"], p["slug"], p["slug"]]) + "\n"
                if new != line:
                    lines[i], changed = new, changed + 1
        if changed:
            tmp = BANK.with_suffix(".tmp")
            tmp.write_text("".join(lines))
            tmp.replace(BANK)
            print(f"updated {changed} practice rows in {BANK}")
        nc_slugs = {r["neetcode_slug"] for r in bank.values()}
        add = [p for p in problems if p["origin"] == "plus" and p["slug"] not in full_bank]
        clash = [p["slug"] for p in add if p["slug"] in nc_slugs]
        if clash:
            raise SystemExit(f"these LeetCode slugs are already NeetCode slugs of other problems: {clash}")
        with BANK.open("a", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            for p in add:
                # A problem NeetCode doesn't host keeps its LeetCode slug in both columns, so the log's key is unique.
                w.writerow(["plus", p["category"], p["title"], p["difficulty"], p["slug"], p["slug"]])
        print(f"appended {len(add)} problems to {BANK} (tier plus)")


if __name__ == "__main__":
    main()

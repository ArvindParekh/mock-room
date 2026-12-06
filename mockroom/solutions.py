"""The user's own past solutions, so Pair can look up the code they mean when they say "my longest palindromic substring code".

Records come from two places, both through the extension: their LeetCode submission history, read from their own
logged-in LeetCode tab the way LeetCode's Submissions tab reads it (pair.js, syncLeetCode), and every Submit Pair sees
on LeetCode or NeetCode. They're kept in one append-only file, data/solutions.jsonl (git-ignored with the rest of their
data), one record per submission:

    {"site": "leetcode", "id": "1234", "slug": "longest-palindromic-substring", "title": "5. Longest Palindromic
     Substring", "lang": "python3", "status": "Accepted", "at": 1795400000, "code": "...", "source": "import"}

`slug` is LeetCode's slug whenever one is known (a NeetCode problem is mapped through the bank), so one problem is one
slug wherever the user solved it. Pair's tool (pair_tools.py, my_solutions) reads it with find().
"""

import json
import os
import re
import threading
from pathlib import Path

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
# A test server (a stand-in Claude) that doesn't name a file gets a throwaway one: its fake submissions must never
# land among their real ones.
STORE = Path(os.environ.get("PAIR_SOLUTIONS") or (
    Path(__import__("tempfile").gettempdir()) / f"pair-solutions-test-{os.getpid()}.jsonl" if os.environ.get("MOCKROOM_CLAUDE")
    else PREP / "data" / "solutions.jsonl"))
MAX_CODE = 40000
SITES = ("leetcode", "neetcode")
_lock = threading.Lock()


def _clean(r):
    """One record as stored, or None if it isn't one."""
    if not isinstance(r, dict):
        return None
    site, code = r.get("site"), r.get("code")
    slug = str(r.get("slug") or "").strip()
    if site not in SITES or not isinstance(code, str) or not code.strip() or not re.fullmatch(r"[a-z0-9-]{1,100}", slug):
        return None
    try:
        at = int(float(r.get("at") or 0))
    except (TypeError, ValueError):
        at = 0
    return {"site": site, "id": str(r["id"])[:40] if r.get("id") not in (None, "") else None, "slug": slug,
            "title": str(r.get("title") or slug)[:200], "lang": str(r.get("lang") or "")[:30],
            "status": str(r.get("status") or "")[:40], "at": at, "code": code[:MAX_CODE],
            "source": r.get("source") if r.get("source") in ("import", "submit") else "submit"}


def load():
    try:
        lines = STORE.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue  # a torn last line from a crash costs that one record, not the file
        if isinstance(r, dict):
            out.append(r)
    return out


def _key(r):
    # A submission is one record however often it's seen (imported, then seen again at its Submit). A Submit Pair
    # saw without an id (NeetCode) is one record per distinct code.
    return (r["site"], "id", r["id"]) if r.get("id") else (r["site"], "code", r["slug"], r["lang"], r["code"])


def add(records):
    """Store what's new among records. Returns how many were added."""
    fresh = [c for c in map(_clean, records if isinstance(records, list) else []) if c]
    if not fresh:
        return 0
    with _lock:
        seen = {_key(r) for r in load() if r.get("site") and r.get("slug")}
        new = []
        for r in fresh:
            k = _key(r)
            if k not in seen:
                seen.add(k)
                new.append(r)
        if new:
            STORE.parent.mkdir(parents=True, exist_ok=True)
            with STORE.open("a") as f:
                for r in new:
                    f.write(json.dumps(r) + "\n")
    return len(new)


def state():
    """What the extension needs to import only what's new: the newest LeetCode submission it has imported."""
    rs = load()
    lc = [r for r in rs if r.get("site") == "leetcode" and r.get("source") == "import"]
    return {"leetcode_latest": max((r.get("at") or 0 for r in lc), default=0), "count": len(rs),
            "problems": len({r.get("slug") for r in rs})}


def _norm(s):
    s = re.sub(r"^\s*\d+\s*[.)]\s*", "", str(s or "").lower())  # "5. Longest..." and "5) ..." name the same problem
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _score(query, slug, title, aliases=()):
    q = _norm(query)
    if not q:
        return 0.0
    names = {_norm(slug.replace("-", " ")), _norm(title), *(_norm(a) for a in aliases)}
    if q in names or query.strip().lower() == slug:
        return 1.0
    qw = set(q.split())
    best = 0.0
    for n in names:
        nw = set(n.split())
        if not nw:
            continue
        # Words of the problem's name found in what the user said, weighed by how much of the name they cover; a name
        # inside their longer phrase ("my longest palindromic substring code") counts in full.
        cover = len(qw & nw) / len(nw)
        if n and f" {n} " in f" {q} ":
            cover = 1.0
        best = max(best, cover * (0.9 if cover < 1 else 0.98))
    return best


def find(query, lang=None, limit=3, aliases=None):
    """The problems that best match query (a name or slug), each with their latest accepted code per language and, if
    newer, their latest attempt that wasn't accepted. aliases: slug -> other names for it (the bank's NeetCode names)."""
    by_slug = {}
    for r in load():
        if r.get("slug") and isinstance(r.get("code"), str):
            by_slug.setdefault(r["slug"], []).append(r)
    scored = []
    for slug, rs in by_slug.items():
        title = max(rs, key=lambda r: r.get("at") or 0).get("title") or slug
        s = _score(query, slug, title, (aliases or {}).get(slug, ()))
        if s >= 0.6:
            scored.append((s, slug, rs, title))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for s, slug, rs, title in scored[:limit]:
        rs = sorted(rs, key=lambda r: r.get("at") or 0, reverse=True)
        accepted = {}
        for r in rs:
            if r.get("status") == "Accepted" and r.get("lang") not in accepted:
                accepted[r.get("lang")] = r
        picks = list(accepted.values())
        if lang:  # their language now first
            picks.sort(key=lambda r: 0 if (r.get("lang") or "").startswith(lang[:4]) else 1)
        latest = rs[0]
        if latest.get("status") != "Accepted" and (not picks or latest["at"] > picks[0]["at"]):
            picks.insert(0, latest)
        out.append({"slug": slug, "title": title, "score": round(s, 2), "submissions": len(rs), "picks": picks[:3]})
    return out

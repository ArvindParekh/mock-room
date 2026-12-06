"""The speech-to-text bake-off: the user reads a known script aloud once, every engine transcribes the same audio live, and
each transcript is scored against the script. Because the script is known word for word, no hand-correction is
needed, and the score is for their voice, their accent and interview vocabulary, which no public benchmark measures.

Two numbers per engine: word error rate over everything, and how many of the technical terms came through, since a
misheard "threads" costs more in an interview than a dropped "the".
"""
import datetime as dt
import json
import re
from pathlib import Path

PREP = Path(__file__).resolve().parent.parent
RESULTS_MD = PREP / "data/stt-bakeoff.md"
RESULTS_JSON = PREP / "data/stt-bakeoff.json"

# Interview-style answers, packed with the words a dictation model gets wrong. Spelled the way they're spoken (no
# digits or symbols), so formatting choices like "O(n)" vs "O of n" don't count as errors.
SCRIPT = [
    "So a process gets its own address space, and the operating system isolates it from other processes. Threads "
    "live inside one process, so they share the heap and the global variables, but each thread has its own stack "
    "and its own registers.",
    "If two threads both increment a shared counter a million times, the final value is usually less than two "
    "million. The increment is a load, an add and a store, so updates get lost. A mutex or an atomic counter fixes "
    "that race condition.",
    "For this problem I'd use a sliding window with a hash map that counts characters. Each pointer moves at most n "
    "times, so it's linear time, and the extra space is bounded by the alphabet. Let me dry run it on the second "
    "example before I code it.",
    "I'd fetch the applications in a use effect with an empty dependency array, keep loading and error state, and "
    "ignore stale responses in the cleanup function so a slow request can't overwrite a newer one.",
    "On the database side I'd add an index on the customer id and the created at column. A B tree index turns that "
    "query from a full table scan into a range scan, and I'd check it with explain analyze.",
    "On my last project I trained a gradient boosted model on the click logs. A leaky feature inflated the "
    "validation score, so I split the data by time instead, and the offline metric finally matched the experiment.",
]
TERMS = ["process", "address space", "threads", "heap", "stack", "registers", "increment", "mutex", "atomic",
         "race condition", "sliding window", "hash map", "pointer", "linear time", "dry run", "use effect",
         "dependency array", "cleanup function", "stale", "index", "B tree", "table scan", "range scan",
         "explain analyze", "gradient boosted", "click logs", "leaky feature", "validation score", "offline metric"]

SPOKEN = {"ok": "okay", "btree": "b tree", "b-tree": "b tree", "useeffect": "use effect", "hashmap": "hash map",
          "api": "a p i", "apis": "a p i s", "2": "two", "5": "five", "1": "one"}


def words(text):
    # Numbers first: "1,000,000" must match before commas are stripped below.
    text = re.sub(r"\b1,000,000\b", " a million ", text.lower().replace("’", "'"))
    text = re.sub(r"[^a-z0-9,' ]+", " ", text.replace("-", " "))
    out = []
    for w in text.replace(",", " ").split():
        w = w.strip("'")
        out += SPOKEN.get(w, w).split()
    return out


def wer(ref, hyp):
    """Word error rate: (substitutions + deletions + insertions) / words in the reference, by edit distance."""
    r, h = words(ref), words(hyp)
    prev = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        cur = [i] + [0] * len(h)
        for j in range(1, len(h) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
        prev = cur
    return prev[-1] / max(1, len(r))


def term_hits(hyp):
    flat = " " + " ".join(words(hyp)) + " "
    hits = [t for t in TERMS if " " + " ".join(words(t)) + " " in flat]
    return hits, [t for t in TERMS if t not in hits]


def score(results):
    """results: {engine: transcript}. Returns {engine: {wer, terms, missed}} sorted best first."""
    ref = " ".join(SCRIPT)
    scored = {}
    for engine, hyp in results.items():
        hyp = str(hyp or "")
        hits, missed = term_hits(hyp)
        scored[engine] = {"wer": round(wer(ref, hyp), 4), "terms": f"{len(hits)}/{len(TERMS)}", "missed": missed,
                          "words_heard": len(words(hyp))}
    return dict(sorted(scored.items(), key=lambda kv: (kv[1]["wer"], -len(kv[1]["missed"]))))


def save(script, results):
    scored = score(results)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    runs = json.loads(RESULTS_JSON.read_text()) if RESULTS_JSON.exists() else []
    runs.append({"at": now, "scored": scored, "transcripts": results})
    RESULTS_JSON.write_text(json.dumps(runs, indent=1))
    lines = [f"\n## {now}", "| Engine | Word error rate | Technical terms heard | Missed terms |", "|---|---|---|---|"]
    for engine, r in scored.items():
        lines.append(f"| {engine} | {r['wer']:.1%} | {r['terms']} | {', '.join(r['missed']) or '-'} |")
    if not RESULTS_MD.exists():
        RESULTS_MD.write_text("# Speech-to-text bake-off\n\nEach run: you read the Mock Room's script once and every "
                              "engine transcribed the same audio live. Lower word error rate is better.\n")
    with RESULTS_MD.open("a") as f:
        f.write("\n".join(lines) + "\n")
    return {"scored": scored, "best": next(iter(scored), None)}


def summary():
    """The latest run, for the setup screen."""
    if not RESULTS_JSON.exists():
        return None
    runs = json.loads(RESULTS_JSON.read_text())
    return runs[-1] if runs else None

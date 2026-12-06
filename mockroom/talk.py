"""Talking a round over with its interviewer, after it's done.

Each round can have one conversation, kept in its folder as `talk.jsonl`, so it's there whenever the user comes back to
it. The interviewer on the other end is a fresh `claude -p` process (the room's Interviewer class) given the whole
round as context: transcript with its private notes, final code, scorecard, answer key, practice since, and the
conversation so far. So a process that was closed for being idle (or a server restart) picks up exactly where the
conversation left off.

The server wires this in with configure(); the routes are /api/talk (history) and /api/talk/ask (one reply, streamed).
"""
import datetime as dt
import json
import os
import re
import threading
import time
from pathlib import Path

import review

ROOM = Path(__file__).resolve().parent
PREP = ROOM.parent
PROMPT = ROOM / "prompts" / "talk.md"
MODEL = os.environ.get("MOCKROOM_TALK_MODEL", "opus")
IDLE_CLOSE = 20 * 60  # a conversation left alone this long frees its process
MAX_LIVE = 2
MAX_TEXT = 20000      # one message: enough for a pasted file

_factory = None       # (system prompt path, log path) -> an Interviewer
_lock = threading.Lock()
_live = {}            # round folder -> Talk


def configure(factory):
    global _factory
    _factory = factory


class TalkError(Exception):
    pass


def history(d):
    out = []
    try:
        lines = (d / "talk.jsonl").read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if isinstance(m, dict) and m.get("who") in ("you", "them") and isinstance(m.get("text"), str):
            out.append(m)
    return out


def interviewer_name(d):
    """The name the interviewer gave itself in the round ("I'm Dana"), if it did."""
    for line in review._read(d, "events.jsonl").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("who") == "interviewer":
            m = re.search(r"\b(?:I'm|I am|my name is|this is)\s+([A-Z][a-z]+)\b", e.get("text", ""))
            return m.group(1) if m else ""
    return ""


def context(d):
    """Everything the interviewer knows about the round, as its system prompt."""
    parts = [PROMPT.read_text(), (ROOM / "prompts" / "rubric.md").read_text()]
    name = interviewer_name(d)
    if name:
        parts.append(f"In the round you introduced yourself as {name}.")
    parts.append("## The round (transcript, with your private notes and their final code)\n"
                 + (review._read(d, "transcript.md") or "(no transcript)"))
    card = review._read(d, "scorecard.md")
    parts.append("## The scorecard they were given\n" + (re.sub(r"```json.*?```", "", card, flags=re.S).strip() or "(not scored)"))
    check = review.check_md(review.load_check(d))
    if check:
        parts.append(check.replace("## Objective check", "## The objective check", 1))
    a = review.load_answer(d)
    if a:
        lang = review.fence(a.get("lang") or "")
        reqs = "\n".join(f"- [{r.get('yours')}] {r.get('requirement')}: {r.get('note')}" for r in a.get("requirements") or [])
        fixes = "\n".join(f"- `{f.get('match')}`: {f.get('problem')} Fix: {f.get('fix')}" for f in a.get("fixes") or [])
        parts.append(f"## The answer key (written after the round)\nApproach: {a.get('approach')}\n\n"
                     f"```{lang}\n{a.get('code')}\n```\n\nRequirements against their code:\n{reqs}\n\n"
                     f"The bugs in their final code:\n{fixes}")
    tries = review.attempts(d)
    if tries:
        parts.append("## Their practice on this problem since the round\n" + "\n".join(
            f"- {t['at']}: {t['met']} of {t['total']} requirements met, {t['repeated']} first-time mistakes repeated. "
            f"{t['summary']}" for t in tries))
    retakes = review.retakes_of(d)
    if retakes:
        parts.append("## Retakes of this round\n" + "\n".join(
            f"- {r.name}: {review.scorecard_summary(review._read(r, 'scorecard.md')).get('verdict', 'not scored')}"
            for r in retakes))
    units = (PREP / "map" / "units.tsv")
    if units.exists():
        rows = [l.split("\t") for l in units.read_text().splitlines()]
        head = rows[0] if rows else []
        idx = {k: head.index(k) for k in ("id", "title", "status") if k in head}
        if len(idx) == 3:
            parts.append("## Their learning map's units (id, title, status)\n" + "\n".join(
                f"- `{r[idx['id']]}` {r[idx['title']]} ({r[idx['status']]})" for r in rows[1:]
                if len(r) > max(idx.values())))
    past = history(d)
    if past:
        parts.append("## This conversation so far (continue it; don't repeat yourself)\n" + "\n\n".join(
            f"**{'Candidate' if m['who'] == 'you' else 'You'}:** {m['text']}" for m in past[-40:]))
    return "\n\n".join(parts)


class Talk:
    def __init__(self, d):
        self.d = d
        self.iv = None
        self.lock = threading.Lock()
        self.last_used = time.time()

    def _start(self):
        prompt = self.d / "talk-prompt.md"
        prompt.write_text(context(self.d))
        self.iv = _factory(prompt, self.d / "talk.log")

    def ask(self, text):
        """Yield the reply's text as it streams; the exchange is saved once the reply is complete."""
        if not self.lock.acquire(blocking=False):
            raise TalkError("busy")
        try:
            self.last_used = time.time()
            if self.iv is None:
                self._start()
            reply = []
            try:
                for chunk in self.iv.turn(text):
                    reply.append(chunk)
                    yield chunk
            except Exception:
                # A broken process is replaced next time, from the saved conversation.
                self.close_process()
                raise
            now = dt.datetime.now().isoformat(timespec="seconds")
            with (self.d / "talk.jsonl").open("a") as f:
                f.write(json.dumps({"who": "you", "text": text, "at": now}) + "\n")
                f.write(json.dumps({"who": "them", "text": "".join(reply).strip(), "at": now}) + "\n")
        finally:
            self.last_used = time.time()
            self.lock.release()

    def close_process(self):
        iv, self.iv = self.iv, None
        if iv:
            threading.Thread(target=iv.close, daemon=True).start()


def get(d):
    with _lock:
        t = _live.get(d)
        if t is None:
            if len(_live) >= MAX_LIVE:
                idle = [k for k, v in _live.items() if not v.lock.locked()]
                if idle:
                    _live.pop(min(idle, key=lambda k: _live[k].last_used)).close_process()
            t = _live[d] = Talk(d)
        return t


def ask(d, text):
    text = str(text or "").strip()[:MAX_TEXT]
    if not text:
        raise TalkError("nothing to send")
    if not _factory:
        raise TalkError("not configured")
    return get(d).ask(text)


def start_over(d):
    """Put this conversation aside (kept as talk-<time>.jsonl) and start a fresh one."""
    with _lock:
        t = _live.pop(d, None)
    if t:
        t.close_process()
    f = d / "talk.jsonl"
    if f.exists():
        f.rename(d / f"talk-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}.jsonl")


def reap():
    with _lock:
        for d, t in list(_live.items()):
            if time.time() - t.last_used > IDLE_CLOSE and not t.lock.locked():
                _live.pop(d).close_process()


def close_all():
    with _lock:
        for t in _live.values():
            t.close_process()
        _live.clear()

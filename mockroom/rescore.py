#!/usr/bin/env python3
"""Score a saved round again, with the scorer as it is now. The saved round is never touched without --apply.

    python3 mockroom/rescore.py <round-id> [--out DIR] [--apply]
    python3 mockroom/rescore.py <round-id> --use DIR     (apply a copy scored earlier with --out DIR)

The round folder is copied into DIR (a temporary folder by default) and scored there, the way the room scores a
round that just ended: a fresh answer key (an older key was written after, and from, the old scorecard), their final
code checked against it, then the scorers. It prints the new scorecard and the copy's path. The copy keeps the round
folder's name, which says what kind of round it is.

--apply puts the result into the real round: the old scorecard is kept as scorecard-<date>.md, and the new
scorecard, answer key, check and scorer report replace it. data/mocks.md keeps its line for the round, with a
"Re-scored" line added under it, so the history shows both.

Rounds from before the room recorded call timing have "[He interrupted you; ...]" notes glued to their words. They're
rewritten as the (room) lines a round gets now, stating only what the old note shows: how far the interviewer got,
not who started first, which the old room didn't record.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review  # noqa: E402
import server  # noqa: E402  (importing it doesn't start it; it wires review's sandbox)

OLD_NOTE = re.compile(r'^(- \[[0-9:–]+\] )\*\*(Candidate|\(event\)):\*\* \[He interrupted you; you had got as far as "(.*?)"\.\]\s*',
                      re.M)

OLD_EVENT = re.compile(r'^(- \[[0-9:–]+\] )\*\*(\(event\)):\*\* He interrupted you; you had got as far as "(.*?)"\.\s*$', re.M)


def modern_transcript(md):
    """An older transcript with its interruption notes as (room) lines."""
    def room(m):
        stamp, who, heard = m.group(1), m.group(2), m.group(3).strip()
        if not heard:
            note = ("The interviewer's last reply was never said aloud: the candidate's words reached the room before any "
                    "of it was audible, so it stopped. The candidate didn't hear it.")
        else:
            note = (f"The candidate and the interviewer were talking at once; the interviewer stopped after \"{heard}\" "
                    "and the candidate didn't hear the rest. (This round predates the room recording who started first; most such "
                    "overlaps are call timing.)")
        return f"{stamp}**(room):** {note}\n{stamp}**{who}:** "
    md = OLD_NOTE.sub(room, md)
    # A note that went out as its own part of a turn, with nothing after it.
    return OLD_EVENT.sub(lambda m: room(m).rsplit("\n", 1)[0], md)


def apply(src, d, card):
    """Put a scored copy's results into the real round, keeping the old scorecard and the mock log's line."""
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(src / "scorecard.md", src / f"scorecard-{stamp}.md")
    for name in ("scorecard.md", "answer.json", "check.json", "scoring.json"):
        if (d / name).exists():
            shutil.copy2(d / name, src / name)
    summary = server.card_json(card)
    log = server.MOCKS_LOG.read_text()
    rel = f"`{src.relative_to(server.PREP)}/`" if src.is_relative_to(server.PREP) else f"`{src}/`"
    line = (f"- Re-scored {dt.date.today()} (rubric with anchors, objective check, three scorers): "
            f"{summary.get('verdict', '?')}. Scores: {json.dumps(summary.get('scores', {}))}")
    at = log.find(f"- Files: {rel}")
    if at >= 0:
        end = log.find("\n", at)
        end = len(log) if end < 0 else end
        log = log[:end] + "\n" + line + log[end:]
        server.MOCKS_LOG.write_text(log)
    print(f"applied to {src} (old scorecard kept as scorecard-{stamp}.md)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--out")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--use", help="a folder from an earlier run's --out: apply the copy scored there, as it was "
                                  "shown, instead of scoring again")
    a = ap.parse_args()
    src = review.round_dir(a.round)
    if not src:
        sys.exit(f"no round {a.round!r} in {review.SESSIONS}")
    if not review.scorecard_summary(review._read(src, "scorecard.md")).get("verdict"):
        sys.exit(f"{a.round} was never scored (too short, or scoring failed), so there's nothing to score again")
    if a.use:
        d = Path(a.use) / src.name
        card = review._read(d, "scorecard.md")
        if not server.card_json(card).get("verdict") or not (d / "scoring.json").exists():
            sys.exit(f"no re-scored copy of {a.round} in {a.use}")
        apply(src, d, card)
        return
    meta = review.meta(src)
    base = Path(a.out or tempfile.mkdtemp(prefix="rescore-"))
    d = base / src.name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(src, d, ignore=shutil.ignore_patterns("practice", "talk*.jsonl", "talk*.log", "talk-prompt.md"))
    for stale in ("answer.json", "answer.error", "check.json", "scoring.json"):
        (d / stale).unlink(missing_ok=True)
    md = modern_transcript(review._read(d, "transcript.md"))
    (d / "transcript.md").write_text(md)
    original = review.round_dir(meta.get("retake_of"))
    retake = review.retake_brief(original) if original else None
    editor = review.mode_of(d) in review.EDITOR_MODES and bool(review.pad_parts(d))
    card = server.score_round(d, md, meta.get("unit"), retake, editor=editor)
    (d / "scorecard.md").write_text(card)
    print(card)
    print(f"\n(rescored copy: {d})")
    if a.apply:
        apply(src, d, card)


if __name__ == "__main__":
    main()

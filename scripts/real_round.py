#!/usr/bin/env python3
"""A real interview, into the Mock Room's practice loop.

A scored mock round teaches the room something by itself (mockroom/coach.py): its problem comes back to redo from a
blank editor against an answer key, the reps that train what went wrong move to the front, a new rep is written for
any gap no rep covers, and once the redo holds, slightly different problems follow. A real interview had none of
that: its lesson lived in /prep's notes. This writes one in as a round folder, so the same machinery runs on it:

  sessions/mocks/<date>-<HHMMSS>-<mode>-<company>-real/
    round.json      real: true, its name, company, length
    events.jsonl    the problem as it was given, plus the function a redo is checked on, as one pad entry
    transcript.md   the header History reads, the problem, their account from the debrief, their final code
    solution.py     their final code
    scorecard.md    the debrief: what happened and what to fix, with a json line (solved, topic, fix_first).
                    Never a rubric score: the rubric judges mock rounds only.
    debriefed       /prep has already debriefed it

then writes the answer key (mockroom/review.py) and the lesson (mockroom/coach.py), as the room does after scoring.
The round's page in History shows the debrief, the lesson, the review and the redo.

Usage:
  real_round.py add SPEC.json [--no-lesson]   write the round in; then the answer key and the lesson (a few minutes)
  real_round.py lesson ROUND_ID               (re)work out the lesson for one already written in
  real_round.py list                          the real interviews written in so far

SPEC.json (what /prep's debrief knows):
  {"date": "2026-01-20", "time": "10:00", "company": "acme", "round_name": "Acme phone screen", "mode": "coding",
   "minutes": 45, "editor": "coderpad", "topic": "Merge overlapping meeting times",
   "prompt": "the problem exactly as it was given, examples included; indent drawings and examples by 4 spaces so
              the room shows them as code, spaces kept",
   "redo": "optional: the function a redo writes, with its signature line, when the original had none",
   "final_code": "their code when it ended", "solved": false,
   "account": "what happened, in their words where possible", "went_well": "...", "fix_first": "..."}
"""
import argparse
import datetime as dt
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mockroom"))
sys.path.insert(0, str(ROOT / "scripts"))

import review  # noqa: E402  (mockroom/review.py: where rounds live, the answer key)

MODES = {"coding": "Coding", "lld": "Low-Level Design"}  # rooms with a Python editor: a redo can be checked
REQUIRED = ("date", "time", "company", "mode", "minutes", "topic", "prompt", "final_code", "solved", "account")


def runner(cmd, cwd, timeout, stdin="", env=None):
    """The room's runner, as the coach and the answer key expect it: (stdout tail, stderr tail, exit code or None on
    a timeout). The server's own one also caps output size; this one runs only model-written keys and reps, once."""
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout, env=env,
                           start_new_session=True, errors="replace")
        return p.stdout[-20000:], p.stderr[-20000:], p.returncode
    except subprocess.TimeoutExpired as e:
        return (e.stdout or "")[-20000:] if isinstance(e.stdout, str) else "", "", None


def script(name):
    return importlib.import_module(name)


def folder_name(spec):
    day = dt.date.fromisoformat(spec["date"])
    hh, mm = (int(x) for x in str(spec["time"]).split(":")[:2])
    company = "".join(ch for ch in str(spec["company"]).lower() if ch.isalnum() or ch == "-").strip("-") or "none"
    return f"{day.isoformat()}-{hh:02d}{mm:02d}00-{spec['mode']}-{company}-real"


def check_spec(spec):
    missing = [k for k in REQUIRED if k not in spec or spec[k] in (None, "")]
    if missing and missing != ["final_code"]:  # no code at all is a real outcome; the rest isn't optional
        raise SystemExit(f"spec is missing: {', '.join(missing)}")
    if spec["mode"] not in MODES:
        raise SystemExit(f"mode must be one of {', '.join(MODES)}: only those have an editor a redo can be checked in")
    dt.date.fromisoformat(spec["date"])
    if not review.stub_from_pad(spec["prompt"] + "\n\n" + (spec.get("redo") or "")):
        raise SystemExit('neither "prompt" nor "redo" has a def or class line: add "redo" with the function a redo '
                         "writes, so it can be checked")


def write_round(spec):
    check_spec(spec)
    d = review.SESSIONS / folder_name(spec)
    if d.exists():
        raise SystemExit(f"{d} already exists")
    d.mkdir(parents=True)
    minutes = int(spec["minutes"])
    meta = {"mode": spec["mode"], "company": spec["company"], "minutes": minutes, "real": True,
            "round_name": spec.get("round_name") or "", "editor": spec.get("editor") or "", "topic": spec["topic"],
            "problem": None, "unit": None, "retake_of": None, "debriefed": dt.date.today().isoformat()}
    (d / "round.json").write_text(json.dumps(meta, indent=1))
    # One pad entry: the room treats a later entry as a follow-up, hidden until the first part works, and the redo's
    # instructions have to be there from the start.
    pad_text = spec["prompt"].strip() + ("\n\n" + spec["redo"].strip() if spec.get("redo") else "")
    pads = [{"t": 0, "who": "pad", "text": pad_text}]
    (d / "events.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pads))
    code = (spec.get("final_code") or "").rstrip() + "\n"
    (d / "solution.py").write_text(code)
    pad = "\n\n".join(p["text"] for p in pads)
    (d / "transcript.md").write_text(
        f"# Real interview, {d.name}\n\n- Round: {MODES[spec['mode']]}, {minutes} min planned, {minutes}:00 actual\n"
        f"- Company: {spec['company']}\n- Real interview ({spec.get('round_name') or 'not a mock'}), from /prep's "
        f"debrief on {dt.date.today():%b %d}. Not a transcript: their account.\n\n## Pad\n{pad}\n\n## Transcript\n"
        f"**(their account, from the debrief):** {spec['account'].strip()}\n\n## Final code\n```python\n{code}```\n")
    summary = {"real": True, "solved": bool(spec["solved"]), "topic": spec["topic"],
               "fix_first": spec.get("fix_first") or ""}
    card = [f"**What happened.** {spec['account'].strip()}"]
    if spec.get("went_well"):
        card.append(f"**What went well.** {spec['went_well'].strip()}")
    if spec.get("fix_first"):
        card.append(f"**Fix first.** {spec['fix_first'].strip()}")
    card.append("```json\n" + json.dumps(summary) + "\n```")
    (d / "scorecard.md").write_text("\n\n".join(card) + "\n")
    (d / "debriefed").write_text("A real interview, written in from /prep's debrief.\n")
    return d


def lesson(d):
    """The answer key first (the redo is checked against it), then the coach's lesson, as after a scored round."""
    review.configure(runner)
    coach = importlib.import_module("coach")
    coach.configure(script, runner)
    if not review.load_answer(d):
        print("writing the answer key (a minute or two)…", flush=True)
        a = review.write_answer(d)
        print(f"  answer key: {'verified' if a.get('verified') else 'NOT verified: ' + (a.get('check_output') or '')[-300:]}")
    if not coach.eligible(d):
        raise SystemExit("this round can't have a lesson (too old, or no editor)")
    old = script("lessons").lessons().get(d.name)
    if old:
        print("it already has a lesson; leaving it")
        return old
    print("working out what changes in your practice (a few minutes)…", flush=True)
    l = coach.plan(d)
    print(f"  {l['summary']}")
    for x in l["reps"]:
        print(f"  rep: {x['id']}: {x['why']}")
    for x in l["new_reps"]:
        print(f"  new rep: {x['id']}: {x['why']}")
    if l["again"]:
        print(f"  redo from blank: #/practice/{d.name}, from tomorrow")
    for x in l["next"]:
        print(f"  then: {x['slug']}: {x['why']}")
    return l


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("spec")
    a.add_argument("--no-lesson", action="store_true")
    b = sub.add_parser("lesson")
    b.add_argument("round")
    sub.add_parser("list")
    args = ap.parse_args()
    if args.cmd == "add":
        d = write_round(json.loads(Path(args.spec).read_text()))
        print(f"written in: {d}\n  its page: mockroom://round/{d.name}")
        if not args.no_lesson:
            lesson(d)
    elif args.cmd == "lesson":
        d = review.round_dir(args.round)
        if not d:
            raise SystemExit("no such round")
        lesson(d)
    else:
        for d in sorted(review.SESSIONS.glob("*-real")):
            m = review.meta(d)
            print(f"{d.name}  {m.get('round_name') or m.get('company')}: {m.get('topic')}")


if __name__ == "__main__":
    main()

# Reps, and a stream that starts where you are

The design behind the reps and the practice stream, after NeetCode's
[My Brain after 569 Leetcode Problems](https://youtu.be/8wysIxzqgPI) (May 2023, 8 minutes). It's for the common
situation of knowing "a brief about multiple different patterns" but not being able to solve a new problem alone,
even an Easy half the time.

## What the video says
- After 100 problems NeetCode still "wasn't able to consistently solve a new problem for the first time". The
  jump came later: going from 100 to 250 was faster than the first 100, and by then DFS, BFS and binary search were
  "as easy for me as writing a for loop", with union-find and Dijkstra under five minutes.
- Easy problems are what make the basics solid. Order matters: trees before graphs, backtracking before DP.
- Python, because only the basic syntax and the standard data structures are needed, learned while solving.
- Stop after 45 to 60 minutes and study the solution, as long as you understand exactly why it works.
- Readiness is a probability, not a switch. NeetCode's bar: a Medium you've never seen, in 20 to 25 minutes, is about an
  80% chance at most big-tech loops.
- Review old problems; NeetCode's own tool for it was multiple-choice quizzes on each problem's trick. Many learners skip
  quizzes, so nothing here is a quiz.

## The bottleneck it targets
In a typical early practice log, most "solved" problems are old solves, and a helper's journal of error
explanations and questions is mostly Python: set operations, dict views, method names, operator precedence,
mismatched names. The templates aren't automatic either: a redo of a graph Medium can still take many hints.

So the bottleneck is below problem solving: syntax and templates take the working memory a new problem needs.
Solving more problems trains that layer too, but slowly and noisily. Reps train it directly.

## What was built
- **Reps** (`scripts/reps.py`, the Mock Room's `#/reps`). About 50 Python reps (one tool each, 1 to 2 minutes, each
  aimed at a common slip) and 45 building blocks (one pattern's core template each), each block with two variants
  (90 in all). Each is a real function typed in the editor and checked by tests: typed along with the reference the
  first time, then from the blank signature against a target. At pace moves it out (1, 3, 7, 16, 35, 75 days);
  passed but not yet at pace brings it back in two days or so; a miss brings it back tomorrow.
- **A stream at your level** (`scripts/practice.py` `level_for`): Practice picks Easies and gentle Mediums (by
  LeetCode's acceptance rate, `research/practice/acceptance.tsv`) until your first tries at new problems show more.
- **NeetCode's bar on the Practice page**: new Mediums solved without an algorithm hint within 25 minutes.
- **What the room knows** (`scripts/insights.py`, the Mock Room's `#/you`): every file read together into one
  picture, below.

Pair's timer already matches the video's line: its overtime nudge comes at about 30 minutes on an Easy and 45 on a
Medium, and a shown solution logs as a fail, so the problem comes back as a review.

## A correction: templates break on the modified versions interviews ask
Memorizing a template can work against you in the interview, because interviewers ask "a modified version", and
NeetCode got good "by just doing a lot of problems". The research agrees (varied practice transfers to new problems
better than repeating one version; interviewing.io's 2025 survey: 58% of interviewers ask variants of known
problems). So:
- **Problems are the main work; reps are a warm-up.** The day's reps stop at a time budget; what doesn't fit stays
  due for tomorrow ("Do them now too" if you want).
- **A new block comes only when a real problem trips on its pattern** (a fail, or a hint with real hints), starting
  down its prerequisites; the pattern that beat you most often goes first. No roadmap of blocks for their own sake.
- **Blocks rotate through variants.** From memory, a block comes back as the base, then each variant: the same idea
  bent the way interviewers bend it (Max Area of Island for the flood fill, House Robber II for house robber, Insert
  Interval for merge intervals...), written so that pasting the base template fails. You practice the idea and how
  it bends, not one function. Python reps stay as they are: syntax is fluency, there's nothing to bend.

**Revised after** (`research/neetcode-learning/README.md`): two later NeetCode videos are explicit that the *core*
algorithms (binary search, DFS, BFS, sliding window and a dozen more) are "your first target", to under five minutes
from blank, before anything else. So 16 core blocks come in by themselves, one a day, against that bar; every other
block still comes only when a problem pulls it in, and the variants start once a core block is under five. The daily
reps budget is 25 minutes.

## Fair to you (after an audit of every judgment the system makes)
- **Time is the time you were at it.** Reps count only while the page is in front of you and you have typed or moved
  in the last 45 seconds, never while the room runs your tests; Pair logs active minutes (it stops counting 5
  minutes after your last key, click or scroll), so a tab left open overnight is not a 600-minute solve. Targets
  include 20 seconds to read the task, allow 15% grace, and stretch to your own pace per deck (at most x1.5) once
  there's data.
- **A first try is the verdict.** A second approach the same day, or a retype after seeing the answer, doesn't
  change the schedule (today.py), the pattern levels or the difficulty level. Recall checks aren't first tries.
- **The level is stable.** It moves at most one step a day, needs enough new problems behind it, and has a margin
  before stepping down. Python questions to Pair count as most of a solve, not half.
- **Old imports are "untested", not "okay".** The bar counts a problem as new only if you never solved it before,
  your old LeetCode history included. A same-day recall of a rep just learned is "extra" and moves nothing.
- **Too little data says so** instead of judging: the bar notes when it rests on fewer than five problems.

## What the room knows (`scripts/insights.py`)
Read from the log, Pair's journal, reps, the activity journal (active vs wall minutes, runs, problems left without
logging; `scripts/activity.py`), the practice stream and the mock rounds:
- trends by week: new problems tried and solved without an algorithm hint, Pair's error explanations per problem
  (the clearest measure of Python fluency), reps at pace;
- where it hurts: the Python you keep reaching for (matched to its rep by the same `signals:` the reps use), the
  kinds of error Pair explained, the patterns that beat you and the blocks for them, patterns with only old solves;
- how you practice: hours and days, the share of redos, problems past NeetCode's 45 to 60 minute line, problems
  worked on and never logged, asking Pair for the answer, rough moments;
- mock round verdicts, every automatic adaptation with its reason, and what to do next, with the reason from your
  own numbers. The same picture drives the app: Pair's journal pulls Python reps forward, the log pulls blocks, your
  first tries set the level, your pace sets the targets, and what you actually finish sets the daily caps.

## The content
Each rep file follows the format in `reps/README.md` and was checked with a script that runs the tests on the
reference (all pass), on the empty starter (none pass), and on a copy with each listed mistake planted in it (each
is caught, and the pasted-base-template mistake for every variant). Then a separate review read every
file for accuracy.

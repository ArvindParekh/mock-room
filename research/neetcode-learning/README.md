# Repetition, the core, and why: NeetCode on how to learn

The design behind the loop (agains and nexts) and the core reps, from two NeetCode videos:
- [How I would learn Leetcode if I could start over](https://youtu.be/aHZW7TuY_yo) (NeetCodeIO, May 2024, 18 min)
- [My Theory of Learning Faster](https://youtu.be/LMsiWvUc9bI) (NeetCodeIO, Feb 2024, 6 min)

Both were read in full from YouTube's captions. The first pass (`research/reps/README.md`) came from
[My Brain after 569 Leetcode Problems](https://youtu.be/8wysIxzqgPI).

## What the videos say
**The brain is a circuit; training it is slow, using it is fast.** Learning something builds "a little circuit" in
your brain: slow, effortful, sometimes days. Once it's there, using it is instant: "which algorithm do I need?
DFS, boom." The catch: doing something once doesn't build the whole circuit. "Remember that time you solved a
LeetCode problem, thought you understood it, and later tried to do it again but you couldn't?" Next time you get
parts of it, slowly.

**So: repetition, and two concrete forms of it.**
- "Why not solve the same problem the next day?" After you looked at the solution and got it to pass, you only
  think you understand it; it hasn't sunk in. While it's fresh, the redo "might not take you more than like 15
  minutes". The classic mistake he describes: a binary-search Medium, an hour with the solution, done for the day,
  then a month later another binary-search Medium beats you and you feel bad. "You tricked yourself."
- "The next day, ideally, a slightly different problem." The brain can memorize, which in machine-learning terms
  is overfitting to one problem. A similar problem fires the same circuit plus a new node or two, so it stays
  "loose enough that it can be extended". Building a couple of new nodes on the fly is possible; a whole new
  circuit on the fly isn't. That's why the NeetCode 150 groups similar problems together.

**The core algorithms are the first target, not solving problems fast.** "The target that most people set... I
want to be able to look at a LeetCode problem and solve it quickly. That in my opinion is the wrong target. You
should get really good at just core algorithms." Binary search, DFS, BFS, sliding window and the rest. His curve
for binary search: 30 to 60 minutes the first time, then 15, 10, 8, and eventually under five ("I could probably do
it in like 30 seconds"). "Ten times in a week or a month" is enough; DFS and BFS take longer, maybe four hours for
ten. "You could say I memorized it, or you could say I deeply understand it; the point is I could implement it very
quickly." The payoff: on a Medium you aren't "juggling two things at once", rebuilding BFS and applying it; all the
thinking goes to applying it. And: "if it takes you 10 minutes to implement basic binary search, you shouldn't even
be attempting medium problems."

**Use it or lose it.** A circuit you don't use gets deallocated, like RAM. He can still write DFS fast because he
keeps solving these problems.

**The next level is why it works.** Hard problems, and some Mediums, need more than applying a core algorithm:
knowing why it works, the way math is proofs, not formulas. `l < r` or `l <= r`? "I don't think it's worth
memorizing." Come up with examples, walk through them with pen and paper, think of edge cases that would break the
solution. "If you're the type of person who, when you get stuck, just goes blank and stares at your screen... type
out some notes, some comments." Nobody can do the thinking for you.

**Structure.** Kids learn with repetition, handwritten notes, explaining their thinking, and a schedule of one
subject an hour; adults with eight free hours procrastinate. The learning curve is flat at first, then climbs.

## The failure mode it targets
- **What beat you doesn't come back while fresh.** A typical practice log has plenty of problems that beat the
  learner (a fail, real algorithm hints, or a looked-up solution), and almost none of them redone within two days.
  When one comes back a week or more later, it often beats them again. That's the "you tricked yourself" story. A
  spaced review that's only a two-minute spoken check is the trap itself: thinking you could write it.
- **The core isn't automatic.** If an Easy like Binary Search still needs a hint, that's "shouldn't be attempting
  Mediums yet" territory by NeetCode's bar, and it's why Mediums then cost an hour and many hints.
- **Pulling blocks in only after a problem fails cuts the core out.** That's right for the 45 templates in general,
  and wrong for the dozen-and-a-half core algorithms, which NeetCode says to drill first.

## What was built
**1. The loop** (`scripts/loop.py`; Today, Practice, Pair, You). Every problem whose latest attempt beat you and
that you haven't solved alone since is an **again**: due the next day, written from a blank editor. A recall check
doesn't count, because writing it is the point. A fresh one (beaten in the last two days) is about 15 minutes, no
peeking. An older one says to re-read the solution until you can say why it works, then close it and write it. All
the fresh ones come each day, plus two older ones, most recent first, so a backlog never buries the fresh ones.
Once an again is solved alone, its **next** follows: a slightly different problem, meaning one the bank says builds
on it (its variation; Course Schedule → Course Schedule II), or else one of the same pattern, the same difficulty
first, the one more trusted lists include first, the gentler first. It's offered for a week. The Practice stream
won't hand that problem out unlabeled meanwhile, and the agains aren't also listed as two-minute reviews.
- Today shows them first in the coding queue, under a strip with **the day in NeetCode's order**: reps (the core
  first), again, next, new. Each step says what's left, and the step that has work left is lit.
- Practice shows them above the stream ("Before new problems").
- Pair knows: its header says "Again today: from a blank editor", the corner says it once, and **Start from
  blank** puts LeetCode's own starter code in place of your last attempt, which LeetCode keeps in the editor. It's
  one edit, so Ctrl+Z brings the old code back; on NeetCode, its reset button does it. On an again, Pair's hints
  start over and climb slower. After the log, Pair offers the next problem, or says it comes back tomorrow.
- The record (the You page): of the times a problem beat you, how many came back while fresh, came back later or
  haven't yet, and whether they stuck. Plus a weekly trend, "beaten, then redone while fresh".

**2. The core** (`scripts/reps.py` `CORE`; the Reps page). Sixteen algorithms come in by themselves, one a day, at
most three on the go at once:
- binary search, two pointers, sliding window, the bracket stack;
- reversing a list, tree depth by recursion, level order;
- grid DFS, the adjacency list with components, grid BFS, topological sort (Kahn's);
- the top-k heap, subsets, union-find, 1-D DP, and Dijkstra.

That's NeetCode's named ones, plus neetcode.io's Core Skills graph list (matrix DFS and BFS, the adjacency list,
topological sort, union-find, Dijkstra). The bar is NeetCode's: from the blank signature, every test passing, in under
five minutes of active time, with no stretching to anyone's pace and no grace. It has to hold on two recall days in a
row (each day's first recall only; a skipped day doesn't break the run, a slow one does). Until then it's due every day, NeetCode's "ten times in a week". After that it spaces out on
the usual ladder, and the variants start bending it: first the circuit, then extending it. Over five again, or a
miss, and it's daily again ("use it or lose it"). The Reps page has a card for it: each algorithm with every try
plotted against the five-minute line. A block a problem pulled in still comes, and it takes the day's core slot if
it's core. The day's reps budget went from 15 to 25 minutes to make room.

**3. Why, by example** (Pair's prompt).
- A boundary question ("`<` or `<=`?", "`mid` or `mid + 1`?") gets its answer plus the smallest input where the two
  choices differ, so you can decide the next one yourself.
- A level-1 hint is often a tiny input to trace by hand.
- A stuck nudge on a nearly empty editor (going blank) asks you to write the plan as comments, or to work the
  first example by hand.

**4. Insights that agree with the videos.** "Fewer redos, more first tries" is gone. It contradicted the method:
redoing what beat you is the point. What to redo first is the agains. The suggested next steps are in NeetCode's
order: the again, the core, new problems.

## DFS and BFS, side by side
Both traversals are practiced side by side for the graph reps where both are right; where only one is, they aren't,
and the rep says why.
- **Both right: counting.** Number of Islands and connected components count what one flood reaches, so the order
  of the flood doesn't matter. Each has a **twin** (`reps/blocks/grid-flood-bfs.py`, `graph-build-bfs.py`, `twin
  of:` in the file): the same problem with a queue, its own rep and five-minute clock, in as soon as the DFS one is
  learned (it's one algorithm two ways, so it doesn't wait for a core slot or use a new block's room; while it's
  new it comes after the day's due reps, which never wait behind a new one), then right after the DFS one every day
  both are due. After the BFS one, the DFS version sits under the reference with the lines that change marked: the
  import, the flood, and where the bounds check lives. Not after the DFS one: that would hand over the answer to
  the rep that comes next. The why: the "what if the grid is huge?" follow-up (recursion depth) and the
  fewest-steps problems, which only BFS solves.
- **Only BFS: fewest steps.** Rotting Oranges, 01 Matrix, Shortest Path in Binary Matrix. A DFS version would be
  practice at a wrong answer, so there's no twin; `grid-bfs` now says why a queue and not a DFS.
- **Already both:** trees (`tree-depth` is DFS, `level-order` is BFS) and topological sort (`topo-sort` is Kahn's,
  a BFS; `cycle-dfs` and its variant `cycle-dfs--order` are the DFS way).
- **Not doubled: the variants.** Max Area, Closed Islands and the rest bend the idea; the BFS form is the same
  change each time, so doubling every variant would double the time for nothing new.

## What deliberately isn't built
- **No quizzes or "say the invariant" drills.** Many learners skip quizzes (NeetCode's own included). The "why"
  lives where you already are: Pair's answers, and the rep notes you read after a rep.
- **No hard gate on Mediums until the core is fluent.** NeetCode says you shouldn't attempt them, but a gate would
  stop you the day before a real round, and the app recommends, never forces. The core comes first in the day
  instead.
- **No change to the two-minute checks for old clean solves.** Spaced reviews of something you solved alone are
  maintenance; the full rewrite is for what beat you.

# The practice bank: what's in it and why

Built 2026-11-30 for the Mock Room's Practice page (`#/problems`) and `scripts/practice.py`. It answers the question
"NeetCode 150 is great, but what after that, and how do I practice without doing LeetCode blindly?"

## What's in it
525 problems, each tagged by hand with its exact pattern (54 of them, `patterns.tsv`), the problem it builds on, and
its twist in one line (`curation.tsv` for the NeetCode 250, `additions.tsv` for the rest).
- **The NeetCode 250** (Blind 75 + NeetCode 150 + 100 more), already the bank behind `today.py`.
- **275 more** (184 Medium, 49 Easy, 42 Hard), picked from the trusted lists and from what companies ask:
  - [Grind 169](https://www.techinterviewhandbook.org/grind75?weeks=26&hours=40&grouping=none) (by Blind 75's author)
  - [LeetCode Top Interview 150](https://leetcode.com/studyplan/top-interview-150/)
  - [LeetCode 75](https://leetcode.com/studyplan/leetcode-75/)
  - [Sean Prashad's LeetCode Patterns](https://seanprashad.com/leetcode-patterns/) (updated 2026-11-29)
  - LeetCode's company tags for about 470 companies, five time windows each, from
    [liquidslr/leetcode-company-wise-problems](https://github.com/liquidslr/leetcode-company-wise-problems)
    (36k stars, updated Oct 2026). These give each problem its "asked" score (how many companies tag it, how many in
    the last six months, and how often the big ones do) and its company list.
- Left out on purpose: SQL and shell problems, trivial warm-ups that teach nothing, most Premium-only problems (27
  kept, hidden unless you turn Premium on), and niche topics with no new-grad evidence (segment trees, KMP, bitmask DP).

The lists are saved here (`grind169.txt`, `top-interview-150.txt`, `leetcode-75.txt`) so a rebuild doesn't depend on
those pages staying up.

## How it picks
- **One problem at a time, mixed and unlabeled (the default).** Each pick happens when you ask for the next one, so
  it uses your latest results. The rules below hold over any ten in a row. Interleaving similar-looking problems trains the "which pattern is this?"
  skill an interview tests. [Rohrer & Taylor 2007](https://digitalcommons.usf.edu/psy_facpub/1767/): 63% vs 20% on a
  test a week later, even though mixed practice *felt* worse (60% vs 89% during practice). A meta-analysis of 59
  studies ([Brunmair & Richter 2019](https://pubmed.ncbi.nlm.nih.gov/31556629/)) finds the benefit is largest when
  categories look alike. No study tests this on LeetCode itself; this is an extrapolation.
- **Builds on what you did.** Only patterns you have started (or whose anchor problem you solved), weighted toward shaky
  patterns, patterns not seen in a while (spacing; [Cepeda et al. 2006](https://pubmed.ncbi.nlm.nih.gov/16719566/)),
  and the most asked. At most one brand-new pattern in any ten, starting at its anchor problem.
- **At your level, then mostly Mediums.** The mix follows your first tries (`level_for` in practice.py; problems new
  to you count fully, a first redo of an old solve a third). Level 1 is about 60% Easies and only the gentlest Mediums,
  by LeetCode's acceptance rate (60% or more; `acceptance.tsv`, from LeetCode's public problem list on 2026-12-01),
  with no Hards; it moves up once your Easies clear 70% and your Mediums 50% and 70%. NeetCode's own advice is that
  easy problems are what make the basics solid (research/reps/README.md). At the top level: a warm-up to start each
  day, about 15% Hard (never two in a row), the rest Medium; Hards go to 25% once you have 100 Mediums, following
  interviewing.io's data that past that point a Hard is worth about 2.3 Mediums
  ([interviewing.io, 2025](https://interviewing.io/blog/how-well-do-leetcode-ratings-predict-interview-performance)).
- **Variants on purpose.** interviewing.io's 2025 survey of 63 FAANG interviewers: none had dropped algorithm rounds,
  and 58% now ask variants or multi-part versions of known problems
  ([source](https://interviewing.io/blog/how-is-ai-changing-interview-processes-not-much-and-a-whole-lot)). So every
  added problem names what it builds on and what's different.
- **One pattern, labeled** (a track) for learning a new pattern: a short block first, then it joins the mixed stream.
- **A company's most asked**, for the last weeks before a loop (small startups usually aren't in LeetCode's data; most mid-size and big
  companies are).

## Rebuilding
```bash
git clone --depth 1 https://github.com/liquidslr/leetcode-company-wise-problems /tmp/companies
curl -sO https://raw.githubusercontent.com/seanprashad/leetcode-patterns/main/src/data/questions.json
python3 scripts/practice_build.py --companies /tmp/companies --patterns-json questions.json
```
`acceptance.tsv` is LeetCode's acceptance rate per bank problem, from its public GraphQL problem list (`questionList`,
100 per page, `acRate`). The company repo's own "Acceptance Rate" column is unusable (Burst Balloons above Two Sum).
`--bank` also appends any new additions to `data/problems.tsv` (tier `plus`); existing rows are never changed.

## Honest limits
- Company tags are self-reported and biased toward famous problems. The bank uses them for ranking, not as truth.
- The pattern tags, "builds on" links and twists are one curator's reading of each problem. A wrong one is a one-line fix in
  `curation.tsv` or `additions.tsv`, then a rebuild.
- Premium flags come from Sean Prashad's list plus the curator's own knowledge; a few may be off.

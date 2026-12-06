# Practical rounds

**Why this area:** startups test building, not puzzles. Many start with a timed take-home on CoderPad; Stripe's
2027 new-grad onsite had AI coding, API integration and bug-squash rounds; Meta and Google are piloting AI-assisted
rounds.

---

## `prac-takehome` Take-homes graders pass (1 h)
**Why it matters:** a common startup first step is a timed shared-editor session (often CoderPad), with no AI.
Graders reject submissions that don't run, have no tests, or hide their assumptions.
**Learn from:** [Jacob Kaplan-Moss on work-sample tests](https://jacobian.org/2021/nov/23/wst-homework/) and
[BigPanda's reviewer checklist](https://medium.com/bigpanda-engineering/secrets-from-the-interview-room-what-reviewers-look-for-in-a-take-home-coding-assignment-1aaec70dabe0).
**The core ideas:**
- It must run, every time: test the obvious path early and keep it working.
- Write your assumptions down at the top as you make them. Graders score the thinking.
- Solve the core well before the edges; say what you'd do next with more time.
- For a product with sensitive data (health, finance): no personal data in logs, validate inputs, handle the failure
  cases.
**Stop here:** at this checklist. Polish beyond it doesn't change the grade.
**Prove it:** one timed 60-minute practice in the Mock Room coding round with the company set, graded against this
checklist by the scorecard.

## `prac-oa` Online assessments: CodeSignal, HackerRank, Coderbyte (0.75 h)
**Why it matters:** the first gate at most mid-size companies and many startups. OAs are scored by tests passed, under a clock, usually with no partial credit for ideas, so tactics matter as much as
skill.
**Learn from:** the invite itself (it states length, language and rules); [CodeSignal's practice
assessments](https://app.codesignal.com/assessments/practice) for its General Coding Assessment (4 questions in 70
minutes) and the [Industry Coding Framework](https://codesignal.com/resource/industry-coding-framework/) (`lld-ica`).
**The core ideas:**
- Read every question first (about 2 minutes), then do them easiest first; don't sink 30 minutes into one.
- Get a correct brute force passing the visible tests, submit, then optimize if time remains. Hidden tests reward
  correctness first, then speed.
- Test the edge cases the visible tests skip (empty input, one element, the maximum size) before submitting.
- Proctored and no-AI means exactly that; it's checked.
**Stop here:** at this checklist and one timed practice run.
**Prove it:** one timed CodeSignal practice assessment (or levels 1 and 2 of an `lld-ica` build) under its real
time limit, following the checklist.

## `prac-ai` AI-assisted coding rounds (2 h)
**Why it matters:** Meta's AI-enabled round (a multi-file problem in three phases: fix a bug, implement a feature,
optimize against tests) and Google's pilot score how well you guide and check an AI, not whether you use one. Canva
fails candidates on judgment in guiding AI. Ask each company in writing whether AI is allowed, round by round.
**Learn from:** [Hello Interview on Meta's AI-enabled round](https://www.hellointerview.com/blog/meta-ai-enabled-coding)
and [Canva's post](https://canva.dev/blog/engineering/yes-you-can-use-ai-in-our-interviews).
**The core ideas:** the scored loop: clarify the requirement, write a bounded prompt for one subtask, read the diff
line by line, run a test that *can* fail, explain the code in your own words, and take over by hand the moment the
AI is wrong. Narrate all of it.
**Stop here:** after two practice sessions; it's a habit, not a body of knowledge.
**Prove it:** one 60-minute session on an unfamiliar repo: a bug fixed and a feature added with an AI assistant in
chat-only mode, narrated, with tests you wrote first.

## `prac-bugsquash` Debugging an unfamiliar codebase (2 h)
**Why it matters:** Stripe's bug-squash round uses real open-source Python libraries. Only for loops that have it.
**Learn from:** practice: clone a mid-size Python library (`requests`, say), run its tests, have a friend or an AI
assistant break something without telling you where, and find it.
**The core ideas:** reproduce first; form a hypothesis before editing; bisect with the tests, `grep` and a debugger;
fix the cause, not the symptom; add a test that would have caught it.
**Stop here:** after one clean run.
**Prove it:** find and fix a planted bug in 45 minutes, narrating.

## `prac-integration` API integration rounds (2 h)
**Why it matters:** Stripe-style rounds: consume a real API across several parts. Only for loops that have it.
**Learn from:** practice against a public paginated API.
**The core ideas:** read the docs before coding; handle pagination, rate limits (back off and retry), errors and
idempotency; get part 1 fully working before part 2. Three of five parts is often enough.
**Stop here:** after one clean run.
**Prove it:** a multi-part integration exercise, three parts working in 45 minutes.

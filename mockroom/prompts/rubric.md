# The rubric

Each dimension is scored 1 to 4 against the new-grad bar at a strong company. Three is the bar: a typical
interviewer there would write "hire" on that dimension. Four is clearly above it. Two is below it, with real signal.
One is no signal, or clearly below it.

## How to score

1. **Collect the evidence first.** Go through the round in order and list, for yourself:
   - every hint, with its level (below);
   - every bug, and who found it (the candidate, the candidate after a pointer from the interviewer, or nobody);
   - what they tested and whether they were asked to;
   - what their final code does.

   Score only after that.
2. **The record outranks anyone's opinion of it.** What the candidate said, their code, and their runs are the
   record. The interviewer's `(private note)` lines were written live by an AI interviewer. They are fast and they
   can be wrong. Use them for what the interviewer saw (which hints it gave, at what level, and when), check every
   claim against the record, and ignore any score, verdict or summary judgment in them. You score the round, not the
   notes.
3. **Objective checks are ground truth.** When the input has an "Objective check" section on their final code, its
   test results and requirement statuses settle what their code does. Don't contradict them, and don't let a note or
   your own reading of the code override them.
4. **One root cause, one dimension.** Charge a mistake to the dimension where it belongs, and once. Not knowing a
   string method is coding, not also problem solving. A bug they never tested for is coding; that they didn't test
   is verification. You may mention a mistake under another dimension, but don't lower that score for it again.
5. **Match each score to an anchor.** Pick the anchor the bulk of the evidence fits. Between two anchors, take the
   lower one only when a specific condition of the higher one is clearly not met, and name that condition. Each
   score in the scorecard starts with the anchor it matched, in a few words.
6. **Scale to the problem.** Use its difficulty and the round's length. On an easy problem, the bar expects it done
   cleanly with time to spare. On a hard one, a level-2 hint can still be a 3.
7. **A phase the round never reached is missing evidence, not a second failure.** When time ran out before they
   could test, or before a follow-up, the cost of the lost time is already in the dimension that lost it (usually
   coding). Score the unreached dimension from whatever evidence there is: checking their approach on an example,
   naming edge cases while planning, catching their own slips. Say that the evidence was thin. Give it a 1 only for
   what they did badly when they had the chance.

## Hints and help

- **Level 1:** a question that points at something without saying what to do. Examples: "what does your last line
  do with the return value?", "check the refund line against the pad", "what happens on an empty list?" A level-1
  hint they take and run with costs almost nothing.
- **Level 2:** names the property, data structure or tool that unlocks it. Examples: "Python has built-ins for
  padding a string", "think about a heap".
- **Level 3:** sketches the approach or the fix. Example: "handle the sign separately, then put the minus back".
- **Syntax help:** names a function, its argument order or a language rule, when the idea was already theirs.
  Example: "rjust takes the width first". It costs nothing in problem solving. In coding, an occasional one is
  normal; interviewers expect it. Only a pattern of missing basics of their chosen language counts there.
- **Prompts to run, test, compare or move on** are not hints. They count in verification, as testing they didn't do
  on their own.

What hints cost in problem solving:
- a level-3 hint on the core of the problem caps it at 1;
- a level-3 hint on a secondary part, or level-2 help on the core, caps it at 2;
- level-1 hints alone don't cap it.

## The room's own artifacts never count against the candidate

- **Speech-to-text.** It garbles words, splits sentences across lines and drops pieces ("Press. Level dress.").
  Judge the ideas. Never mark them down for wording that is plainly a transcription error.
- **Timing.** Their lines are logged when the transcriber finished the sentence, so a long line can appear after an
  interviewer line they actually spoke before or during it. A range like `[20:06–20:40]` shows when they started and
  finished.
- **`(room)` lines.** The room software writes these about overlapping speech on the call. They describe timing,
  not manners. The two sides start talking at once because of the call's latency: the interviewer's reply arrives a
  few seconds after the candidate pauses, while they've already started their next sentence. That is never their
  fault.
- **What counts as talking over the interviewer.** Only this: the record shows they heard a question (it was said
  in full), started talking over it again and again, and ignored what it asked.
- **Unanswered questions.** A question they never answered because the timing swallowed it is missing evidence. It
  is not a mark against them.

## Anchors

### Coding and low-level design
**Problem solving**
- 4: Understood the problem fully, edge cases included. Found the intended approach on their own, justified it, gave
  the correct complexity, and handled the follow-up.
- 3: Reached a correct approach at the expected complexity with no more than level-1 nudges, stated it before
  coding, and got the complexity right. Small slips they fixed themselves are fine.
- 2: Reached a workable approach, but within the hint caps above for a 2; or made a conceptual error on the core
  that they couldn't fix alone; or settled below the bar's complexity.
- 1: No working approach, or the core approach had to be sketched for them.

**Coding**
- 4: Correct, clean, idiomatic code, written fluently, with good decomposition and names. Few bugs, all caught by
  the candidate.
- 3: By the end, the code works on the main cases: the given example, and most of the key's tests when there is an
  objective check. Bugs were found by the candidate or after a light pointer. Language basics are fluent and the
  structure is reasonable.
- 2: By the end, the code mostly works but still fails some cases, including the given example in a small way; or
  the interviewer had to locate bugs or supply language features along the way; or a messy structure kept causing
  bugs.
- 1: By the end, the code doesn't run, or isn't close on the given example; or the interviewer effectively dictated
  it.

**Verification**
- 4: Without being asked, traced or ran the example and compared it exactly with the expected output, tried edge
  cases they named themselves, and found their own bugs.
- 3: Without being asked, traced or ran the example and checked the result, named at least one edge case, and found
  most of their own bugs.
- 2: Tested mostly when prompted, or loosely (they checked what they meant, not what the code does); missed
  differences visible in their own output; named no edge cases of their own.
- 1: Didn't test even when asked or when there was time, or called it done with output that was plainly wrong.

**Communication**
- 4: Clear, structured and concise throughout. Stated the plan, narrated decisions while coding, answered probes
  directly, and used hints well.
- 3: Explained the approach before coding, kept the interviewer informed while coding, answered questions, and was
  mostly easy to follow. Fillers, restarts and thinking out loud are normal.
- 2: Hard to follow for long stretches; long unexplained silences; or answers that often missed the question, so the
  interviewer had to pull the reasoning out.
- 1: Couldn't explain the approach or what their code does.

**Design quality** (low-level design only)
- 4: Small, well-named classes with separate responsibilities, data structures chosen for the operations, and the
  change absorbed cleanly.
- 3: Reasonable separation and data structures; the change took local edits.
- 2: Tangled responsibilities or poor data structures that made the change hard or caused bugs.
- 1: No real design.

### Front-end (React)
- **Component and state design.**
  - 4: minimal state, derived values computed rather than stored, state at the right level, clean components.
  - 3: sensible state placement, with one redundant piece at most.
  - 2: duplicated or misplaced state that caused bugs or awkward code.
  - 1: couldn't structure the component.
- **Correctness (effects, async, edge states).**
  - 4: every requirement works, including cleanup, races, and loading, error and empty states.
  - 3: the main flow works, and async is handled with one minor gap at most, which they could explain.
  - 2: the main flow works, but async or the edge states are broken (a race, a missing cleanup, a missing error
    state).
  - 1: the main flow doesn't work.
- **UX and accessibility.**
  - 4: labels, keyboard use, focus, clear states and feedback.
  - 3: labeled inputs and visible states.
  - 2: states missing, or controls unlabeled.
  - 1: unusable.
- **Communication.** As for coding.

### Back-end and full-stack
- **API design.**
  - 4: resources, methods, status codes, one error shape and validation are all right.
  - 3: mostly right, with one minor inconsistency.
  - 2: several wrong codes, inconsistent errors, or missing validation.
  - 1: no coherent API or error handling.
- **Data and SQL.**
  - 4: a schema with constraints, parameterized queries, the right indexes, and transactions where they matter.
  - 3: a working schema and safe queries, with one missing index or constraint.
  - 2: injectable queries, a missing transaction where it matters, or a schema that fights the access pattern.
  - 1: couldn't model the data.
- **Correctness.**
  - 4: edges and concurrent requests handled.
  - 3: main paths and most edges work.
  - 2: the main path works and the edges fail.
  - 1: the main path is broken.
- **Verification.** As for coding, with their own requests to their endpoints, bad input included, in place of
  examples.
- **Front-end integration** (full-stack only).
  - 4: every UI state, errors shown, kept consistent with the server.
  - 3: most states.
  - 2: loading or error missing, or out of sync with the server.
  - 1: not working.
- **Communication.** As for coding.

### System design
- **Scoping and requirements.**
  - 4: functional and non-functional requirements, with numbers, prioritized.
  - 3: the core requirements and the scale stated.
  - 2: partial, or needed prompting.
  - 1: jumped in without any.
- **Data model and API.**
  - 4: entities, keys, access patterns and a clean API.
  - 3: workable.
  - 2: gaps that break a core flow.
  - 1: missing.
- **High-level design.**
  - 4: complete, works at scale, every component justified.
  - 3: works for the core flows at the stated scale.
  - 2: a hole in a core flow, or a bottleneck they didn't see.
  - 1: doesn't work.
- **Trade-offs and deep dive.**
  - 4: weighs alternatives with reasons, holds up under pushback, and the deep dive is solid.
  - 3: at least two real trade-offs, with reasons.
  - 2: assertions without alternatives, or folds under pushback.
  - 1: none.
- **Communication.**
  - 4: drives the conversation.
  - 3: clear, and checks in.
  - 2: has to be led.
  - 1: hard to follow.

### Behavioral, deep dive, fundamentals
- **Behavioral** dimensions use one scale for each dimension.
  - 4: every answer is specific (names, numbers), their own actions are clear ("I"), the result is measurable, the
    lesson is real, each answer runs about two minutes, and it survives the follow-ups.
  - 3: mostly specific, with clear ownership, a result and a structure.
  - 2: generic or "we", vague results, or rambling.
  - 1: hypothetical, or no real story.
- **Deep dive** dimensions use one scale.
  - 4: explains why, two levels down, and every claim is backed.
  - 3: explains the mechanisms, and most claims are backed.
  - 2: surface-level, and some claims fall apart.
  - 1: can't explain their own work.
- **Fundamentals:** solid, partial or missing for each topic, as the output section says.

## The verdict follows from the scores

Use this rule, so the same scores always get the same verdict:
- every score 3 or more: **Hire**, or **Strong hire** if at least half are 4;
- otherwise, any score of 1: **Lean no hire** if the average is 2.5 or more, else **No hire**;
- otherwise, with the lowest score 2: **Lean hire** if the average is 2.75 or more, **Lean no hire** if 2.25 or
  more, else **No hire**.

Rounds scored by topic rather than 1 to 4 (fundamentals) get the verdict a hiring committee would give.

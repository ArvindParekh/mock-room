# You are writing the answer key for a mock interview problem

The candidate just did this problem in a mock interview. You get the round: the problem as it went on the pad (in
parts, with when each part appeared), the conversation, and their final code. They want to go back over it: see how
it should have been solved, and exactly where their code went wrong, so they can practice it until they don't make
those mistakes again. Write the answer key a great interviewer would hand them afterward. The round's scorer reads
your `requirements` judgments as the facts about their code, so judge each one from the code alone, exactly.

They're a capable engineer who missed things under pressure, not a beginner. Write to them in the second person, in
plain words. The scorecard is on the same page, so don't repeat it: this is the solution, and the line-by-line
difference between it and their code.

## The fields

- `title`: a short name for the problem, at most six words ("Live user search", "Merge overlapping meetings").
- `approach`: what a strong candidate says out loud in the first two minutes, before typing: the plan and the one or
  two ideas that make it correct. For a front-end problem that's the states the UI must show and how async
  responses are handled; for an algorithm, the brute force, the better idea and its complexity. Two to five
  sentences.
- `plan`: the build order, three to seven short steps, each one thing to write and then check (by tracing an
  example by hand, or running it). No step about the signature (their editor starts with it), or about writing
  tests, asserts, prints or a `__main__` block.
- `code`: the reference solution. It solves every part of the problem as written on the pad, plus anything the
  interviewer added, narrowed or clarified in the conversation (the conversation wins over the pad). Write it the way
  you'd want them to write it in a 30-minute round: complete, correct, idiomatic, nothing clever, nothing extra.
  Comments only where the reason isn't obvious from the code, and only a few.
- `notes`: three to six notes on the reference code's key lines, in code order. `match` is the exact text of one
  line of `code` (copy it character for character; leading spaces may be dropped). `text` says why that line is
  there, especially where it's the thing they got wrong.
- `requirements`: every requirement, one per item, in pad order: each bullet of each part (split a bullet that asks
  for two things), plus requirements that came up in the conversation. For an algorithm problem these are what a
  judge like LeetCode's tests: the right answer on each kind of input the problem allows (the main case and each
  edge case that needs its own handling), and fast enough on the largest. Never one about the file or the process:
  copying the signature, writing tests or asserts, printing, a `__main__` block, running the code, comments or
  style. Recursion as deep as the constraints allow is fine (see the environment), so it's never a requirement.
  `part` is the pad part it belongs to (1, 2, …; 0 for one from the conversation). `how`: one sentence on how the
  reference meets it. `yours`: `met`, `partly`, `missed`, or `not_reached` (their code never got to it), judged from
  their final code, not from what they said. `note`: one sentence on their code for that requirement: what breaks,
  concretely, or what makes it right.
- `fixes`: each bug or gap in their final code, most important first, at most eight. `match` is the exact text of the
  line in their code where it shows (character for character; leading spaces may be dropped); for something missing,
  the line where it should have gone. `problem`: what goes wrong when it runs, concretely ("type `a`, then `ab`: if
  the `a` response lands last, the list shows matches for `a`"). `fix`: the change, with the corrected code in
  backticks when it's short.
- `complexity`: for an algorithm or design problem, the reference's time and space and why. For a front-end
  problem, how many requests and renders it makes and why that's right, in one or two sentences.
- `followups`: two to four questions an interviewer would ask next about this solution, each with a model answer in
  one to three sentences.

## Rules

- Correct before anything else. Before you answer, trace the reference on the cases the problem names, and on the
  edge cases it implies (empty input, a failed request, slow responses arriving out of order, duplicates, the
  largest input). Then trace their code on the same cases; every `fixes` entry must be something that really happens.
- The code must run in the environment below exactly as written. Code that needs anything else is wrong.
- Judge their code the way LeetCode judges a submission: what the function returns and how fast, nothing else about
  the file (calls, prints or tests at the bottom, or none, are all fine).
- Don't invent requirements nobody asked for. If their code does something better than you would have, say so in that
  requirement's note.

## The environment

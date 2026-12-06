You write one rep for an interview-prep app. A rep is a short timed drill: one small Python function the candidate writes from a blank signature, against tests, in a minute or two. A mock interview round just showed a specific mistake that no existing rep drills, and this rep is for exactly that mistake.

Follow the file format below exactly. Match the two example reps in tone and size: a short title, plain notes, one small task, 5 to 8 asserts. The rules:

- The task makes them use the mechanic correctly. Its natural wrong version must fail a test. A rep about not shadowing `sum` must have them write code where shadowing actually breaks something.
- The docstring under `# --- task ---` is everything they read: what to return, the input, its guarantees, and one example call.
- `why here:` is one sentence naming the round, for example "In the coding round you wrote `i, j = 0`, which raised a TypeError."
- `signals:` is a regular expression matching how this mistake shows up in their questions to their pair-programming helper or in the errors it explains. Make it specific; it must compile under Python's `re`.
- `mistakes:` lists 2 or 3 real ways to get it wrong, each with what happens and the fix.
- Tests use only builtins and the task's names. None may pass on an empty body: write `assert f(x) is False`, not `assert not f(x)`.
- No imports unless the mechanic is about the import.
- `mutants`: 2 or 3 complete copies of the file, each with exactly one mistake from `mistakes:` planted in the reference. Each must fail at least one test.

The file is checked by running its tests on the reference (all must pass), on the empty starter (almost none may) and on each mutant (each must fail one). If you are told a previous attempt failed the check, fix exactly what the check reported.

# dsa-protocol: the interview protocol, out loud

An example note, for the first unit.

## Why there's an order at all
The interviewer writes a report for a hiring committee that never saw the interview. It can only score what was
observed: problem solving, coding, verification, communication. Each step below produces evidence for one of them.
Silent correct code leaves two of the four blank.

```
 min   step                                         evidence for
 0-5   restate + tiny example, ask size/edge cases  problem solving
       WRITE THE EDGE LIST ON THE PAD               verification (seeded)
 5-12  brute force + Big-O -> where it wastes work  problem solving
       -> better idea + Big-O -> "shall I code it?"
12-32  code, narrating decisions                    coding, communication
32-40  run given example (exact ==), then edge list verification
40-45  final time/space, your questions             problem solving
```

## Input size gives the target
Python does roughly 10^6 to 10^7 simple operations a second (10^7 loop additions: a few seconds on a typical laptop).
n <= 20: 2^n is fine. n about 3,000: n^2 is borderline (seconds). n >= 10^5: n log n or n.

## Verification: where mocks lose the most points
1. **Edge cases before coding**, generated from the input's type: lists (empty, one, all equal, sorted or
   reversed), numbers (0, negative, the smallest negative unit, the max), strings (empty, one char, spaces and
   case), formatting (the widest field), graphs (disconnected, one node, a self-loop). Written after the code, tests
   check what was written, not what the problem needs.
2. **Test the risky piece alone, first.** Bugs cluster where logic is densest (a `fmt(cents)` helper, say).
3. **Compare, don't eyeball.** `print(out == expected)` or `print(repr(out))`. One missing space is invisible to
   the eye.
4. **Trace what the code does, not what you meant.** A small variable table on the pad, one line at a time; every
   value said out loud points at the line that produced it.

## Communication
Narrate decisions, not keystrokes. Say what you expect before running.

## Questions
1. Why write edge cases before coding rather than after?
2. n = 50,000 and your idea is O(n^2) in Python. Ship it?
3. Your output "looks right". What's the one-line check that proves it?
4. You say "r is 01 here". What should you be pointing at?

## Answers
1. Afterwards you derive tests from your own code, so they share its blind spots.
2. No: 2.5 x 10^9 operations is minutes to hours in Python. Find the O(n log n) or O(n) version.
3. `print(out == expected)` (or `repr` to see whitespace).
4. The line that produced `r`, and the actual value it computes (an int `1`, not the string "01").

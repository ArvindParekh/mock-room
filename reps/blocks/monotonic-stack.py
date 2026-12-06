"""Next warmer day with a monotonic stack

id: monotonic-stack
order: 80
patterns: monotonic-stack
needs: stack-match
minutes: 4
problem: daily-temperatures

shape: Keep a stack of days still waiting for a warmer one; their temperatures go down from bottom to top. Each new
day pops every colder day off the top, because it is their answer, then waits on the stack itself.

key lines:
- `res = [0] * len(temps)` starts every answer at 0, so a day that is never popped already has the right answer.
- `while stack and t > stack[-1][0]:` pops every colder day, not only one: one warm day can answer many.
- `res[stackInd] = i - stackInd` needs the waiting day's index, which is why the stack holds `[temp, index]`.

mistakes:
- Pushing only temperatures loses the day: you need the index to compute `i - stackInd` (pushing only the index
  and reading `temps[stack[-1]]` works too). Looking it up with
  `temps.index(t)` finds the first equal temperature, which is wrong when temperatures repeat.
- `>=` instead of `>`: an equal temperature isn't warmer, so `[30, 30, 40]` must give `[2, 1, 0]`, not `[1, 1, 0]`.
- Popping with `if` instead of `while`: in `[73, 72, 71, 80]` the 80 answers all three earlier days, not only the
  71.
"""


# --- task ---
def daily_temperatures(temps: list[int]) -> list[int]:
    """For each day i, return how many days after day i you wait for a strictly warmer temperature, or 0 if none
    comes. temps is non-empty. Example: [73, 74, 75, 71, 69, 72, 76, 73] -> [1, 1, 4, 2, 1, 1, 0, 0]."""
    res = [0] * len(temps)
    stack = []  # pair: [temp, index]

    for i, t in enumerate(temps):
        while stack and t > stack[-1][0]:
            stackT, stackInd = stack.pop()
            res[stackInd] = i - stackInd
        stack.append([t, i])
    return res


if __name__ == "__main__":
    assert daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert daily_temperatures([50]) == [0]
    assert daily_temperatures([30, 40, 50, 60]) == [1, 1, 1, 0]
    assert daily_temperatures([90, 80, 70]) == [0, 0, 0]
    assert daily_temperatures([30, 30, 40]) == [2, 1, 0]  # equal isn't warmer
    assert daily_temperatures([70, 70, 70]) == [0, 0, 0]
    assert daily_temperatures([73, 72, 71, 80]) == [3, 2, 1, 0]  # one day answers three
    assert daily_temperatures([89, 62, 70, 58, 47, 47, 46, 76, 100, 70]) == [8, 1, 5, 4, 3, 2, 1, 1, 0, 0]

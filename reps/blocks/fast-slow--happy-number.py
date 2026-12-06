"""Catch a loop in a number sequence

id: fast-slow--happy-number
variant of: fast-slow
order: 170
patterns: fast-slow
needs: reverse-list
minutes: 4
problem: happy-number

shape: Same slow and fast walkers, but there's no list: the next value comes from a function, the sum of the squares
of the digits. Every start ends up in a loop (1 is a loop of its own, since it maps to 1), so race until the walkers
meet and then ask whether they met at 1.

key lines:
- `next_num(x)` peels digits with `x % 10` and `x // 10`: it plays the role of `.next`.
- `slow, fast = n, next_num(n)` starts `fast` one step ahead, because `while slow != fast:` checks before moving.
- `fast = next_num(next_num(fast))` is the double step. There's no None to check for: the sequence never ends.
- `return fast == 1`: they met inside some loop, and only the loop at 1 is happy.

mistakes:
- Pasting the base start, `slow, fast = n, n`, with a check-first `while slow != fast:` never enters the loop, so
  `fast == 1` is False for 19, which is happy. Start `fast` one step ahead (or move first and compare after, as
  the base does).
- A loop that runs only until it reaches 1 never ends for an unhappy number like 2, which cycles through
  4 -> 16 -> 37 -> ... -> 4 forever. Stop when the walkers meet, then check where.
- `x = x / 10` is float division in Python (unlike Java's int division), so the digits come out as fractions and
  the sums are wrong. Use `x // 10`.
"""


# --- task ---
def is_happy(n: int) -> bool:
    """Replace n by the sum of the squares of its digits, again and again. n is happy if this reaches 1. Return True
    if n (a positive integer) is happy, False otherwise. Use O(1) extra memory: catch the loop with a slow and a
    fast walker, not a set. Example: 19 -> 82 -> 68 -> 100 -> 1, so 19 is happy."""

    def next_num(x):
        total = 0
        while x:
            digit = x % 10
            total += digit * digit
            x = x // 10
        return total

    slow, fast = n, next_num(n)
    while slow != fast:
        slow = next_num(slow)
        fast = next_num(next_num(fast))
    return fast == 1


if __name__ == "__main__":
    assert is_happy(19) is True
    assert is_happy(2) is False
    assert is_happy(1) is True  # already at 1
    assert is_happy(7) is True  # 7 -> 49 -> 97 -> 130 -> 10 -> 1
    assert is_happy(4) is False  # 4 is inside the unhappy loop
    assert is_happy(100) is True
    assert is_happy(116) is False
    assert is_happy(1111111) is True  # seven ones -> 7

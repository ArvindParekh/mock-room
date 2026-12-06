r"""Step two variables at once with a, b = b, a + b

id: py-swap
order: 420
minutes: 1.5
why here: Climbing Stairs, and every Fibonacci-shaped DP, is exactly this two-variable update.
signals: a, b = b|tuple assignment|update both at once|two variables

shape: Keep the last two numbers in a and b. Each step, the new pair is (b, a + b), and Python builds the whole
right side before it assigns anything.

key lines:
- `a, b = b, a + b` reads the old a and b on the right, then assigns both. No temporary variable needed.
- `for _ in range(n)` steps n times. `_` says the loop variable isn't used.

mistakes:
- Two lines, `a = b` then `b = a + b`, use the new a in the second line, so b doubles instead: fib(2) comes out 2.
- `return b` is one step ahead: fib(0) gives 1. After n steps the answer is in a.
"""


# --- task ---
def fib(n: int) -> int:
    """The nth Fibonacci number, where fib(0) == 0, fib(1) == 1 and each next one is the sum of the two before it.
    n >= 0. Use a loop, not recursion. Example: fib(6) == 8."""
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


if __name__ == "__main__":
    assert fib(0) == 0
    assert fib(1) == 1
    assert fib(2) == 1
    assert fib(6) == 8
    assert fib(10) == 55
    assert fib(50) == 12586269025

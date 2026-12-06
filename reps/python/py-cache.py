r"""Memoize a recursion with @cache

id: py-cache
order: 380
minutes: 1.5
why here: `@cache` turns a slow recursion into a fast one by remembering answers: it's top-down DP in one line.
signals: @cache|lru_cache|functools|memoi[sz]

shape: Write the plain recursion (the ways to reach stair i are the ways to reach i - 1 plus the ways to reach
i - 2), then put `@cache` above it so each stair is worked out once.

key lines:
- `@cache` on the line above `def climb(i):` stores each result the first time, and later calls return it at once.
- The cached function lives inside ways, the way NeetCode nests `dfs`, so it can see ways's variables.

mistakes:
- Without `@cache`, the same stairs are solved again and again, an exponential number of calls (about 1.6 ** n), so ways(90) never finishes.
- `@cache()` with parentheses raises a TypeError. `cache` is used bare; it's `lru_cache` that takes `()`.
"""
from functools import cache


# --- task ---
def ways(n: int) -> int:
    """How many ways there are to climb n stairs taking 1 or 2 steps at a time. 1 <= n <= 90, so it must be fast.
    Use a nested recursive function with @cache. Example: ways(3) == 3 (1+1+1, 1+2, 2+1)."""

    @cache
    def climb(i):
        if i <= 1:
            return 1
        return climb(i - 1) + climb(i - 2)

    return climb(n)


if __name__ == "__main__":
    assert ways(1) == 1
    assert ways(2) == 2
    assert ways(3) == 3
    assert ways(5) == 8
    assert ways(10) == 89
    assert ways(90) == 4660046610375530309  # only fast with @cache

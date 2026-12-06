"""Count the ways to make an amount

id: dp-coin--ways
variant of: dp-coin
order: 370
patterns: dp-knapsack
needs: dp-1d
minutes: 4
problem: coin-change-ii

shape: Same table with one slot per amount, but each slot counts the ways to make that amount instead of the fewest
coins, and the coin loop moves outside the amount loop. With one coin at a time, every mix of coins gets built in one
fixed order (all the 1s, then all the 2s, ...), so 1 + 2 and 2 + 1 are counted once, as the same mix.

key lines:
- `dp[0] = 1`: there is one way to make 0, take no coins. Every count is built up from this 1, so with a 0 here the
  whole table stays 0.
- `for c in coins:` outside, `for a in range(c, amount + 1):` inside. While coin c is being added, `dp[a - c]` only
  counts mixes of the coins before c and c itself, so no mix is counted twice in another order.
- `dp[a] += dp[a - c]`: the mixes that use coin c at least once, added to the ones found without it. Counting adds
  where the base took the min, and starting the range at c replaces the `a - c >= 0` guard.

mistakes:
- Pasting the base's loops (amounts outside, coins inside) with `+=` counts every order of the same coins: for 3 with
  [1, 2] it finds 1 + 1 + 1, 1 + 2 and 2 + 1, and returns 3 instead of 2. That's a different problem (Combination
  Sum IV). Put the coin loop outside.
- Keeping the base's start of `dp[0] = 0` (or a too-big fill value): there is nothing to build counts from, so every
  answer comes out 0 (or huge). Fill with 0 and set `dp[0] = 1`.
- Returning -1 for an amount no mix can make, out of habit from the base: here that's 0 ways, a real count.
"""


# --- task ---
def coin_change_ways(coins: list[int], amount: int) -> int:
    """Return how many different mixes of coins add up to amount, using as many of each coin value as you like. A mix
    is a multiset: 1 + 2 and 2 + 1 are the same mix. Coin values are positive and distinct; amount >= 0 (one way to
    make 0: no coins). Example: [1, 2, 5], 5 -> 4 (5, 2+2+1, 2+1+1+1, 1+1+1+1+1)."""
    dp = [0] * (amount + 1)
    dp[0] = 1
    for c in coins:
        for a in range(c, amount + 1):
            dp[a] += dp[a - c]
    return dp[amount]


if __name__ == "__main__":
    assert coin_change_ways([1, 2, 5], 5) == 4
    assert coin_change_ways([2], 3) == 0  # no mix makes it: 0 ways, not -1
    assert coin_change_ways([10], 10) == 1
    assert coin_change_ways([1, 2], 3) == 2  # counting orders gives 3: 1+2 and 2+1 are one mix
    assert coin_change_ways([7], 0) == 1  # the empty mix
    assert coin_change_ways([1, 2, 3], 4) == 4
    assert coin_change_ways([5, 3], 1) == 0
    assert coin_change_ways([3, 5, 7, 8, 9, 10, 11], 500) == 35502874

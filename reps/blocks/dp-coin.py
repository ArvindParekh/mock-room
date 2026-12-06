"""Fewest coins for an amount

id: dp-coin
order: 370
patterns: dp-knapsack
needs: dp-1d
minutes: 5
problem: coin-change

shape: To make amount a, the last coin you added was one of the coins c, and before it you had made a - c with as few
coins as possible, so the best for a is 1 plus the smallest best for a - c over every coin. Fill that in for every
amount from 0 up, and the answer is the last slot.

key lines:
- `dp = [amount + 1] * (amount + 1)` gives a slot to every amount from 0 to amount. `amount + 1` stands in for
  infinity: no real answer uses more than `amount` coins, since every coin is worth at least 1.
- `dp[0] = 0`: making 0 takes no coins. Every other amount is built on top of this one.
- `dp[a] = min(dp[a], 1 + dp[a - c])` is the recurrence: coin c last, on top of the best way to make the rest. It's
  Climbing Stairs with "the last step" read as "the last coin".
- `if a - c >= 0` guards it, because a negative index doesn't crash in Python: it quietly reads from the end of the
  list and can invent an answer.

mistakes:
- Filling the list with 0 instead of a too-big value: `min` keeps the 0 every time, so every amount looks free. Fill
  with `amount + 1` (or `float("inf")`) and set only `dp[0] = 0`.
- Returning `dp[amount]` without checking it: an amount no coins can make comes back as `amount + 1` instead of -1.
  Return `dp[amount] if dp[amount] != amount + 1 else -1`.
- Greedy, biggest coin first, gives wrong answers: with coins [1, 3, 4] and amount 6 it takes 4 + 1 + 1 (3 coins),
  but 3 + 3 needs only 2. The DP tries every coin as the last one, which is why it's always right.
"""


# --- task ---
def coin_change(coins: list[int], amount: int) -> int:
    """Return the fewest coins that add up to amount, using as many of each coin value as you like, or -1 if no mix
    of coins makes it. Coin values are positive and distinct; amount >= 0. Example: [1, 2, 5], 11 -> 3 (5 + 5 + 1)."""
    dp = [amount + 1] * (amount + 1)
    dp[0] = 0
    for a in range(1, amount + 1):
        for c in coins:
            if a - c >= 0:
                dp[a] = min(dp[a], 1 + dp[a - c])
    return dp[amount] if dp[amount] != amount + 1 else -1


if __name__ == "__main__":
    assert coin_change([1, 2, 5], 11) == 3
    assert coin_change([2], 3) == -1
    assert coin_change([1], 0) == 0
    assert coin_change([1], 2) == 2
    assert coin_change([1, 3, 4], 6) == 2  # greedy takes 4 first and needs 3 coins
    assert coin_change([5], 3) == -1  # every coin is bigger than the amount
    assert coin_change([2, 5, 10, 1], 27) == 4
    assert coin_change([3, 7], 11) == -1
    assert coin_change([186, 419, 83, 408], 6249) == 20

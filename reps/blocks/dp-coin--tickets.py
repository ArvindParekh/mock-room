"""Cheapest train passes for your trips

id: dp-coin--tickets
variant of: dp-coin
order: 370
patterns: dp-knapsack
needs: dp-1d
minutes: 6
problem: minimum-cost-for-tickets

shape: Same last-coin question, asked about days instead of amounts. The cheapest way to cover every trip up to day d
ends with some pass that covers day d: a 1-day, 7-day or 30-day pass, paid on top of the cheapest cover for the days
before it started. Each "coin" now has its own price instead of counting 1, and a day you don't travel costs nothing.

key lines:
- `dp[d] = dp[d - 1]` on a day you don't travel: nothing new needs covering, so the cost so far carries over.
- `dp[d - 1] + costs[0]`, `dp[max(0, d - 7)] + costs[1]`, `dp[max(0, d - 30)] + costs[2]` are the three "last
  coins". Each adds its price, where the base added 1.
- `max(0, d - 7)` instead of the base's `if a - c >= 0`: on day 3 a week pass still works (bought on day 1, it
  covers days 1 to 7), so near the start it's paid on top of `dp[0]`, nothing, instead of being skipped.
- `dp = [0] * (days[-1] + 1)` and `travel = set(days)`: one slot per calendar day up to the last trip, and a set so
  each "do I travel today" check is O(1).

mistakes:
- Pasting the base's guard skips the long passes in the first days: with days [1, 2, 3] and costs [5, 7, 100] it can
  only buy day passes for 15, but one week pass covers all three for 7. Clamp with `max(0, d - 7)`.
- Pasting the base's `1 + dp[...]` counts passes instead of paying for them: the answer is the fewest passes, not the
  cheapest total. Add `costs[k]`.
- Treating every calendar day as a travel day: with days [1, 100] and costs [2, 7, 15], two day passes cost 4, but
  covering all 100 days costs far more. Carry `dp[d - 1]` over on days off.
"""


# --- task ---
def mincost_tickets(days: list[int], costs: list[int]) -> int:
    """days lists the days of the year you travel (strictly increasing, each 1 to 365, at least one). A 1-day,
    7-day and 30-day pass cost costs[0], costs[1] and costs[2]; a pass bought on day d covers that many days in a
    row starting at d. Return the cheapest total that covers every travel day. Example: [1, 4, 6, 7, 8, 20],
    [2, 7, 15] -> 11 (a day pass on day 1, a week pass on day 4, a day pass on day 20)."""
    travel = set(days)
    dp = [0] * (days[-1] + 1)
    for d in range(1, days[-1] + 1):
        if d not in travel:
            dp[d] = dp[d - 1]
        else:
            dp[d] = min(dp[d - 1] + costs[0],
                        dp[max(0, d - 7)] + costs[1],
                        dp[max(0, d - 30)] + costs[2])
    return dp[-1]


if __name__ == "__main__":
    assert mincost_tickets([1, 4, 6, 7, 8, 20], [2, 7, 15]) == 11
    assert mincost_tickets([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 30, 31], [2, 7, 15]) == 17
    assert mincost_tickets([5], [3, 10, 20]) == 3
    assert mincost_tickets([1, 2, 3], [5, 7, 100]) == 7  # a week pass works before day 7
    assert mincost_tickets([1, 100], [2, 7, 15]) == 4  # days off cost nothing
    assert mincost_tickets([1], [7, 2, 15]) == 2  # a longer pass can be the cheaper one
    assert mincost_tickets([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20], [3, 10, 12]) == 12
    assert mincost_tickets(list(range(1, 366)), [2, 7, 15]) == 187

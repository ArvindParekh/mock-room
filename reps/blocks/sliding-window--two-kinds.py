"""Longest window with at most two kinds

id: sliding-window--two-kinds
variant of: sliding-window
order: 130
patterns: sliding-window
needs:
minutes: 5
problem: fruit-into-baskets

shape: Same window with the same shrink-then-measure loop, but repeats are allowed now; the limit is on how many
different kinds the window holds. A set can't tell you when the last copy of a kind has left, so keep a dict of
counts and delete a kind when its count reaches 0. Then `len(count)` is the number of kinds in the window.

key lines:
- `count[fruits[r]] = 1 + count.get(fruits[r], 0)` takes the new tree in.
- `while len(count) > 2:` shrinks until only two kinds are left.
- `if count[f] == 0: del count[f]`: a kind with count 0 is gone from the window, but its key would still be counted
  by `len(count)` until you delete it.

mistakes:
- Pasting the base's set, which shrinks on any repeat, keeps windows with no repeats at all: `[1, 1, 1]` gives 1,
  not 3.
- Not deleting a key at count 0 leaves `len(count)` above 2 after the kind has left, so the shrink loop keeps going
  until l runs off the end of the list.
- Updating `res` before the shrink measures a window that holds three kinds: `[1, 2, 3]` gives 3, not 2.
"""


# --- task ---
def total_fruit(fruits: list[int]) -> int:
    """fruits[i] is the kind of fruit on tree i, and the trees stand in a row. Return the length of the longest run of
    consecutive trees that holds at most two different kinds. fruits is non-empty. Example: [1, 2, 3, 2, 2] -> 4
    (the run 2, 3, 2, 2)."""
    count = {}  # kind -> how many trees of it are in the window
    l, res = 0, 0

    for r in range(len(fruits)):
        count[fruits[r]] = 1 + count.get(fruits[r], 0)
        while len(count) > 2:
            f = fruits[l]
            count[f] -= 1
            if count[f] == 0:
                del count[f]
            l += 1
        res = max(res, r - l + 1)
    return res


if __name__ == "__main__":
    assert total_fruit([1, 2, 1]) == 3
    assert total_fruit([0, 1, 2, 2]) == 3
    assert total_fruit([1, 2, 3, 2, 2]) == 4
    assert total_fruit([3, 3, 3, 1, 2, 1, 1, 2, 3, 3, 4]) == 5
    assert total_fruit([1]) == 1
    assert total_fruit([1, 1, 1]) == 3  # repeats are allowed
    assert total_fruit([1, 2, 3]) == 2  # measure after the shrink
    assert total_fruit([1, 2, 1, 3, 3, 3]) == 4
    assert total_fruit([5, 0, 5, 0, 7, 7, 0]) == 4

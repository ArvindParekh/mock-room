"""Backtrack to a sum with exactly k digits

id: combination-sum--k-digits
variant of: combination-sum
order: 270
patterns: backtracking
needs: subsets
minutes: 5
problem: combination-sum-iii

shape: Same take-or-move-on search with a running total, but the candidates are the digits 1 to 9, each usable
once, and an answer needs exactly k of them. So a combination is checked when it's full, and it counts only if its
total is also n.

key lines:
- `if len(cur) == k:` is the stop: record `cur.copy()` only when `total == n`, and return either way, since a
  full combination can't take more digits.
- `if num > 9 or total > n: return`: out of digits, or already over.
- `dfs(num + 1, cur, total + num)` takes the digit and moves on; `dfs(num + 1, cur, total)` after `cur.pop()`
  skips it.

mistakes:
- Pasting the base, which stops on `total == n` alone and stays at the same candidate after taking it, returns
  sums of any length and reuses digits: k = 2, n = 4 gives [2, 2] and [1, 1, 2] as well as [1, 3]. Check the length,
  and move to `num + 1` after taking.
- Checking `total == n` without the length lets a combination of the wrong size through: k = 3, n = 7 also returns
  [3, 4] and [7]. Test `len(cur) == k` first.
- Taking a digit and staying on it, `dfs(num, ...)`, uses a digit twice, so k = 2, n = 18 gives [9, 9] instead of
  []. The digits must be different.
"""


# --- task ---
def combination_sum3(k: int, n: int) -> list[list[int]]:
    """Return every combination of exactly k different digits from 1 to 9 that adds up to n, each combination once,
    in any order (1 <= k <= 9, n >= 1). Example: k = 3, n = 9 gives [[1, 2, 6], [1, 3, 5], [2, 3, 4]]."""
    res = []

    def dfs(num, cur, total):
        if len(cur) == k:
            if total == n:
                res.append(cur.copy())
            return
        if num > 9 or total > n:
            return
        cur.append(num)
        dfs(num + 1, cur, total + num)
        cur.pop()
        dfs(num + 1, cur, total)

    dfs(1, [], 0)
    return res


if __name__ == "__main__":
    assert sorted(map(sorted, combination_sum3(3, 7))) == [[1, 2, 4]]
    assert sorted(map(sorted, combination_sum3(3, 9))) == [[1, 2, 6], [1, 3, 5], [2, 3, 4]]
    assert combination_sum3(4, 1) == []  # four digits can't add up to 1
    assert combination_sum3(1, 9) == [[9]]
    assert combination_sum3(2, 18) == []  # 9 + 9 would use 9 twice
    assert combination_sum3(2, 4) == [[1, 3]]  # not [2, 2]
    assert combination_sum3(9, 45) == [[1, 2, 3, 4, 5, 6, 7, 8, 9]]
    assert len(combination_sum3(3, 15)) == 8

"""Count permutations that pass a rule, pruning early

id: permutations--beautiful
variant of: permutations
order: 280
patterns: backtracking
needs: subsets
minutes: 5
problem: beautiful-arrangement

shape: Same choose, recurse, unchoose over the numbers not used yet, but a number may only go where it fits the
rule, and the answer is a count. Checking the rule before choosing cuts off every ordering that would start badly,
so the search never builds most of the n! orderings.

key lines:
- `dfs(i)` fills position `i`, counting from 1; `if i > n: return 1` means every position is filled, one ordering.
- `if num % i == 0 or i % num == 0:` checked before `used.add(num)`: a number that doesn't fit here is never
  placed, so nothing below it is explored.
- `count += dfs(i + 1)` adds up the orderings from each choice; no `perm` list is needed when only the count matters.

mistakes:
- Pasting the base, building every ordering and checking the rule at the end, is right but explores all n!
  orderings: n = 12 is 479 million of them. Check the rule before you place a number.
- Checking only `num % i == 0` drops half the rule: 1 at position 2 works because 2 is divisible by 1, so n = 2
  must give 2. Test both directions.
- Forgetting `used.remove(num)` after the recursion leaves the number taken for the rest of the search, so most
  orderings are never tried and the count comes out too small.
"""


# --- task ---
def count_arrangement(n: int) -> int:
    """An ordering of the numbers 1 to n is beautiful if at every position i (counting from 1) the number there is
    divisible by i, or i is divisible by it. Return how many beautiful orderings there are (1 <= n <= 15). Example:
    n = 2 gives 2, because [1, 2] and [2, 1] both work."""
    used = set()

    def dfs(i):
        if i > n:
            return 1
        count = 0
        for num in range(1, n + 1):
            if num in used:
                continue
            if num % i == 0 or i % num == 0:
                used.add(num)
                count += dfs(i + 1)
                used.remove(num)
        return count

    return dfs(1)


if __name__ == "__main__":
    assert count_arrangement(2) == 2
    assert count_arrangement(1) == 1
    assert count_arrangement(3) == 3
    assert count_arrangement(4) == 8
    assert count_arrangement(5) == 10
    assert count_arrangement(6) == 36
    assert count_arrangement(8) == 132
    assert count_arrangement(12) == 4010  # 12! orderings are far too many to check one by one

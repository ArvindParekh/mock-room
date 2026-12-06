"""Largest product of a subarray

id: kadane--product
variant of: kadane
order: 420
patterns: kadane
needs:
minutes: 4
problem: maximum-product-subarray

shape: Same walk keeping the best run that ends here, but with products a negative number flips the order: the
smallest (most negative) product so far becomes the biggest once it's multiplied by a negative. So carry both the
biggest and the smallest product of a run ending here, and each new number picks from three: itself alone, itself
times the old max, itself times the old min.

key lines:
- `cur_max = max(n * cur_max, n * cur_min, n)`: the three candidates. `n` alone is the restart, the base's reset,
  but now it's one choice among three instead of a rule about when a run has gone bad. It also handles a 0: after
  it both products are 0, and the next number starts over on its own.
- `tmp = cur_max * n` is saved first, because `cur_min` needs the old `cur_max`, and the line above has replaced it.
- `cur_min = min(tmp, n * cur_min, n)` keeps the most negative run alive, since one more negative turns it into the
  biggest.
- `res = nums[0]` and `cur_max, cur_min = 1, 1`: 1 is "no run yet" for a product, the way 0 was for a sum.

mistakes:
- Pasting Kadane with `*` (reset the running product when it goes negative) throws away the negative run that a
  later negative would flip: on [-2, 3, -4] it returns 3, but the whole array is 24.
- Tracking only the max (`cur_max = max(n * cur_max, n)`) loses the same run: [-2, 3, -4] again returns 3. The min is
  what remembers it.
- Computing `cur_min` from the `cur_max` you already updated multiplies n in twice: on [2, -5, -2, -4, 3] it returns
  480, but the best run is 24 (-2, -4, 3). Save the old max in `tmp` first.
"""


# --- task ---
def max_product(nums: list[int]) -> int:
    """Return the largest product of any non-empty run of consecutive numbers in nums. nums is non-empty and may hold
    negatives and zeros. Example: [2, 3, -2, 4] -> 6 (2, 3)."""
    res = nums[0]
    cur_max, cur_min = 1, 1
    for n in nums:
        tmp = cur_max * n
        cur_max = max(n * cur_max, n * cur_min, n)
        cur_min = min(tmp, n * cur_min, n)
        res = max(res, cur_max)
    return res


if __name__ == "__main__":
    assert max_product([2, 3, -2, 4]) == 6
    assert max_product([-2, 0, -1]) == 0
    assert max_product([-2, 3, -4]) == 24  # two negatives make a positive
    assert max_product([-2]) == -2
    assert max_product([0]) == 0
    assert max_product([2, -5, -2, -4, 3]) == 24
    assert max_product([2, -1, -2]) == 4
    assert max_product([3, -1, 4]) == 4
    assert max_product([0, 2]) == 2  # a run restarts after a zero
    assert max_product([-2, -3, 7]) == 42

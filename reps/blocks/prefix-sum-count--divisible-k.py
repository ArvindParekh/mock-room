"""Count subarrays divisible by k

id: prefix-sum-count--divisible-k
variant of: prefix-sum-count
order: 40
patterns: prefix-sum
needs: two-sum-map
minutes: 4
problem: subarray-sums-divisible-by-k

shape: Same counting of earlier prefixes, but a subarray's sum is divisible by k exactly when the prefix sums at its
two ends leave the same remainder. So the dict counts remainders, `curSum % k`, and each prefix pairs with every
earlier prefix that left the same one.

key lines:
- `rem = curSum % k` and `res += remainders.get(rem, 0)`: you look up the same remainder, not `curSum - k`.
- `remainders = {0: 1}` as in the base: the empty prefix leaves remainder 0, so a subarray from index 0 whose sum
  divides by k is counted.
- In Python `-2 % 5` is 3, never negative, so a negative prefix lands in the same slot as the positive prefixes it
  matches. Java's `%` gives -2, which is why Java solutions add k and take `% k` again.

mistakes:
- Pasting the base's `prefixSums.get(curSum - k, 0)` counts subarrays that sum to exactly k: `[5, 5]` with k = 5
  gives 2, not 3, because the sum 10 divides by 5 too.
- Taking `abs(curSum) % k` to avoid negative remainders breaks the matching: prefixes -2 and 3 differ by 5, but
  their abs remainders are 2 and 3, so `[-2, 5]` with k = 5 gives 0 instead of 1.
- Starting with `{}` instead of `{0: 1}` misses subarrays that start at index 0: `[5]` with k = 5 gives 0.
"""


# --- task ---
def subarrays_div_by_k(nums: list[int], k: int) -> int:
    """Count the contiguous, non-empty subarrays of nums whose sum is divisible by k (a sum of 0 counts). nums is
    non-empty, values may be negative, and k >= 2. Example: [4, 5, 0, -2, -3, 1], k = 5 -> 7."""
    res = 0
    curSum = 0
    remainders = {0: 1}  # prefix sum % k -> how many prefixes left it

    for n in nums:
        curSum += n
        rem = curSum % k
        res += remainders.get(rem, 0)
        remainders[rem] = 1 + remainders.get(rem, 0)
    return res


if __name__ == "__main__":
    assert subarrays_div_by_k([4, 5, 0, -2, -3, 1], 5) == 7
    assert subarrays_div_by_k([5], 9) == 0
    assert subarrays_div_by_k([5], 5) == 1  # starts at index 0
    assert subarrays_div_by_k([5, 5], 5) == 3  # a sum of 10 divides by 5 too
    assert subarrays_div_by_k([-2, 5], 5) == 1  # a negative prefix: -2 and 3 leave the same remainder
    assert subarrays_div_by_k([0, 0], 3) == 3
    assert subarrays_div_by_k([-1, 2, 9], 2) == 2
    assert subarrays_div_by_k([1, 2, 3], 7) == 0
    assert subarrays_div_by_k([2, -2, 2, -4], 6) == 2

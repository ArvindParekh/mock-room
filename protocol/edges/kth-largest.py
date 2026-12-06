r"""K-th largest value

id: kth-largest
order: 100
minutes: 3
problem: kth-largest-element-in-an-array
kinds: single, k-bounds, duplicates, negatives
example: kth_largest([3, 2, 1, 5, 6, 4], 2) == 5

prompt:
You get a list of integers and a k with 1 <= k <= len(nums). Return the k-th largest value: the one that
would be at position k (counting from 1) if you sorted the list from largest to smallest.

    kth_largest([3, 2, 1, 5, 6, 4], 2)  -> 5
"""
import heapq
from collections import Counter


# --- reference ---
def kth_largest(nums: list[int], k: int) -> int:
    heap = []
    for x in nums:
        heapq.heappush(heap, x)
        if len(heap) > k:
            heapq.heappop(heap)
    return heap[0]


# --- mutants ---
def distinct_values(nums, k):
    """duplicates: it sorts set(nums), so repeated values count once: [3, 3, 2] with k = 2 gives 2, not 3."""
    return sorted(set(nums), reverse=True)[k - 1]


def counts_down_exactly(nums, k):
    """duplicates: it subtracts each value's count from k and stops when k hits exactly 0, so when the k-th falls
    inside a run of copies it jumps past 0 and returns None: [3, 3, 2] with k = 1."""
    counts = Counter(nums)
    for value in sorted(counts, reverse=True):
        k -= counts[value]
        if k == 0:
            return value


def top_starts_at_zero(nums, k):
    """negatives: it keeps the top k in a list that starts as k zeros, so when every number is negative the zeros
    never get pushed out and it answers 0."""
    top = [0] * k
    for x in nums:
        for i in range(k):
            if x > top[i]:
                top.insert(i, x)
                top.pop()
                break
    return top[-1]


def no_heapify(nums, k):
    """k-bounds: it takes nums[:k] as the heap but never heapifies it, so heap[0] isn't the smallest; with k equal
    to the length nothing else gets pushed and it returns nums[0]."""
    heap = nums[:k]
    for x in nums[k:]:
        if x > heap[0]:
            heapq.heapreplace(heap, x)
    return heap[0]


def strict_split(nums, k):
    """k-bounds: its quickselect goes into the bigger values only when k < len(bigger), so when k is exactly
    len(bigger) it returns the pivot instead: with k = 1 it often misses the maximum."""
    pivot = nums[len(nums) // 2]
    bigger = [x for x in nums if x > pivot]
    same = [x for x in nums if x == pivot]
    smaller = [x for x in nums if x < pivot]
    if k < len(bigger):
        return strict_split(bigger, k)
    if k <= len(bigger) + len(same):
        return pivot
    return strict_split(smaller, k - len(bigger) - len(same))


if __name__ == "__main__":
    assert kth_largest([4], 1) == 4  # single
    assert kth_largest([3, 1, 2], 1) == 3  # k-bounds
    assert kth_largest([3, 1, 2], 3) == 1  # k-bounds
    assert kth_largest([3, 3, 2], 1) == 3  # duplicates
    assert kth_largest([3, 3, 2], 2) == 3  # duplicates
    assert kth_largest([-1, -5, -3], 2) == -3  # negatives

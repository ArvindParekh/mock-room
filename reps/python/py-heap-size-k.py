r"""A heap capped at k items

id: py-heap-size-k
order: 170
minutes: 1.5
why here: heapq has no size limit, so a heap of size k means popping whenever it grows past k.
signals: heap of size k|size[- ]k heap|cap it|len\(\w+\) > k|heap.*\bk\b items

shape: Push every number into a min-heap and pop whenever it grows past k; the smallest values leave, so the heap
ends up holding the k largest, and `h[0]`, the smallest of those, is the kth largest.

key lines:
- `if len(h) > k: heapq.heappop(h)`: pop only once the heap is over k, so it settles at exactly k items.
- `return h[0]`: the root of a min-heap is its smallest item, and that's the only position a heap fixes.

mistakes:
- `if len(h) >= k` pops one too early and keeps k - 1 items, so `h[0]` is the wrong value (and with k = 1 the heap
  is empty, so `h[0]` raises an IndexError).
- `return h[-1]` assumes the list is sorted. A heap only promises the smallest item at index 0; the rest is in no
  useful order.
- Pushing `-n` (a max-heap) throws away the largest values, so you end up with the kth smallest. Keep the min-heap.
"""
import heapq


# --- task ---
def kth_largest(nums: list[int], k: int) -> int:
    """Return the kth largest value of nums (k = 1 is the largest; duplicates count separately), keeping a min-heap
    of at most k values. 1 <= k <= len(nums). ([3, 1, 5, 4], 2) -> 4."""
    h = []
    for n in nums:
        heapq.heappush(h, n)
        if len(h) > k:
            heapq.heappop(h)
    return h[0]


if __name__ == "__main__":
    assert kth_largest([3, 1, 5, 4], 2) == 4
    assert kth_largest([7], 1) == 7
    assert kth_largest([3, 1, 5, 4], 1) == 5
    assert kth_largest([3, 1, 5, 4], 4) == 1  # k = len(nums): the smallest
    assert kth_largest([2, 5, 5, 1], 2) == 5  # duplicates count separately
    assert kth_largest([-1, -7, -3], 2) == -3
    assert kth_largest([1, 6, 2, 9, 3, 8], 3) == 6

"""Keep the top k in a min-heap

id: heap-top-k
order: 250
patterns: top-k
needs:
minutes: 3
problem: kth-largest-element-in-an-array

shape: Keep the k largest numbers seen so far in a min-heap. Each new number goes in, and if that makes k + 1 the
smallest comes out. At the end the heap's smallest, `heap[0]`, is the kth largest.

key lines:
- `heapq.heappush(heap, n)`, then `if len(heap) > k: heapq.heappop(heap)`: what's popped is smaller than k other
  numbers, so it can't be the answer.
- `return heap[0]`: a min-heap keeps its smallest item at index 0.
- Each push and pop costs O(log k), so the whole pass is O(n log k), better than sorting when k is small.

mistakes:
- `heapq.heappop()` needs the heap: `heapq.heappop(heap)`. heapq is a set of functions over a plain list you pass
  in each time, not a heap object.
- heapq has no size limit: the heap stays at k only because you pop when `len(heap) > k`. Without the pop it holds
  every number and `heap[0]` is the smallest overall.
- Popping when `len(heap) >= k` keeps only k - 1 numbers, so you get the (k - 1)th largest, or an IndexError when
  k is 1.
"""
import heapq


# --- task ---
def find_kth_largest(nums: list[int], k: int) -> int:
    """Return the kth largest number in nums, counting duplicates separately (in [3, 3, 1], the 2nd largest is 3).
    nums is non-empty and 1 <= k <= len(nums). Use a heap of size k."""
    heap = []
    for n in nums:
        heapq.heappush(heap, n)
        if len(heap) > k:
            heapq.heappop(heap)
    return heap[0]


if __name__ == "__main__":
    assert find_kth_largest([3, 2, 1, 5, 6, 4], 2) == 5
    assert find_kth_largest([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4  # duplicates count separately
    assert find_kth_largest([1], 1) == 1
    assert find_kth_largest([2, 1], 1) == 2  # k = 1: the largest
    assert find_kth_largest([2, 1], 2) == 1  # k = len(nums): the smallest
    assert find_kth_largest([-1, -5, -3], 2) == -3
    assert find_kth_largest([7, 7, 7, 7], 3) == 7
    assert find_kth_largest([1, 9, 2, 8, 3, 7], 3) == 7

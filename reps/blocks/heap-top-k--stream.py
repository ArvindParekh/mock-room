"""Keep the kth largest of a stream

id: heap-top-k--stream
variant of: heap-top-k
order: 250
patterns: top-k
needs:
minutes: 5
problem: kth-largest-element-in-a-stream

shape: Same size-k min-heap, but it lives on an object and the numbers arrive one call at a time. Each `add` pushes,
pops if the heap went past k, and answers with `heap[0]`, so each call costs O(log k) no matter how long the stream
has run.

key lines:
- `self.heap = []` and `self.k = k` in `__init__`: the heap has to outlive each call, so it's an attribute.
- `for n in nums: self.add(n)` builds the starting heap through the same code path, so it's trimmed to k from the
  start.
- `add` is the base loop's body: `heapq.heappush(self.heap, val)`, `if len(self.heap) > self.k:
  heapq.heappop(self.heap)`, then `return self.heap[0]`.

mistakes:
- Pasting the base into `add`, keeping every number and rebuilding a heap from all of them on each call, gives the
  right answers but costs O(n log k) per call: a stream of 20,000 numbers takes billions of steps. Keep one heap
  between calls.
- Loading `nums` into the heap without trimming it to k leaves `heap[0]` as the smallest overall, and one pop per
  `add` never catches up: with k = 3 and [4, 5, 8, 2], `add(3)` must give 4. Trim to k in `__init__` too.
- Inside a method the heap is `self.heap`. A bare `heap` raises NameError, or, if you assign it, makes a local list
  that's gone when the call returns.
"""
import heapq


# --- task ---
class KthLargest:
    """Tracks the kth largest number of a stream that grows one number at a time."""

    def __init__(self, k: int, nums: list[int]):
        """Start the stream with the numbers in nums, which may hold fewer than k numbers, even none. k >= 1."""
        self.k = k
        self.heap = []
        for n in nums:
            self.add(n)

    def add(self, val: int) -> int:
        """Add val to the stream and return the kth largest number so far, counting duplicates separately. The
        stream holds at least k numbers once val is added."""
        heapq.heappush(self.heap, val)
        if len(self.heap) > self.k:
            heapq.heappop(self.heap)
        return self.heap[0]


if __name__ == "__main__":
    s = KthLargest(3, [4, 5, 8, 2])
    assert s.add(3) == 4
    assert s.add(5) == 5
    assert s.add(10) == 5
    assert s.add(9) == 8
    assert s.add(4) == 8
    one = KthLargest(1, [])
    assert one.add(-3) == -3
    assert one.add(-5) == -3
    short = KthLargest(2, [0])  # fewer than k numbers to start
    assert short.add(-1) == -1
    assert short.add(1) == 0
    big = KthLargest(100, [])
    for i in range(20000):
        big.add(i)
    assert big.add(-1) == 19900  # a long stream: each add must stay O(log k)

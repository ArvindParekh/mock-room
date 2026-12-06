r"""Push and pop a min-heap

id: py-heap-min
order: 140
minutes: 1.5
why here: `heapq.heappop()` with no heap is a TypeError: heapq's functions take the list as their first argument.
signals: heappush|heappop|heapq|min[- ]heap

shape: A heap in Python is a plain list that you hand to heapq's functions every time; `heappop` always returns the
smallest item.

key lines:
- `heapq.heappush(h, n)`: the list goes first, then the item.
- `[heapq.heappop(h) for _ in range(len(h))]`: `len(h)` is read once, before any pop, so this pops every item.

mistakes:
- `heapq.heappop()` raises a TypeError: heapq is a module of functions, not a heap object, so each call needs the
  list. Write `heapq.heappop(h)`.
- `h.pop()` takes the last item of the list, which is not the smallest. Only `heapq.heappop` keeps the heap order.
"""
import heapq


# --- task ---
def pop_order(nums: list[int]) -> list[int]:
    """Push every number onto a heap with heapq.heappush, then pop them all with heapq.heappop, and return them in the
    order popped (smallest first). [3, 1, 2] -> [1, 2, 3]."""
    h = []
    for n in nums:
        heapq.heappush(h, n)
    return [heapq.heappop(h) for _ in range(len(h))]


if __name__ == "__main__":
    assert pop_order([3, 1, 2]) == [1, 2, 3]
    assert pop_order([]) == []
    assert pop_order([4]) == [4]
    assert pop_order([2, 2, 1, 2]) == [1, 2, 2, 2]
    assert pop_order([-1, -5, 0, 3]) == [-5, -1, 0, 3]
    assert pop_order([5, 4, 3, 2, 1]) == [1, 2, 3, 4, 5]
    assert pop_order([1, 9, 2, 8, 3]) == [1, 2, 3, 8, 9]

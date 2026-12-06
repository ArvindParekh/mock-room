r"""A max-heap by negating

id: py-heap-max
order: 150
minutes: 1.5
why here: heapq is only a min-heap; negating is the standard way to get a max-heap.
signals: max[- ]heap|negat(e|ing|ed) .*heap|heap.*negat

shape: Push `-n` so the biggest number becomes the smallest, then negate each popped value back.

key lines:
- `heapq.heappush(h, -n)`: negate on the way in.
- `-heapq.heappop(h)`: and negate again on the way out, or the answer comes back negative.

mistakes:
- Popping without negating back returns [-3, -2, -1]: the right order, the wrong signs. Write `-heapq.heappop(h)`.
- `heapq.heappop(-h)` raises a TypeError: you can't negate a list. The minus goes on the value the call returns.
"""
import heapq


# --- task ---
def largest_first(nums: list[int]) -> list[int]:
    """Return nums from largest to smallest, by pushing the negated values onto a heapq min-heap and popping them all.
    [3, 1, 2] -> [3, 2, 1]."""
    h = []
    for n in nums:
        heapq.heappush(h, -n)
    return [-heapq.heappop(h) for _ in range(len(h))]


if __name__ == "__main__":
    assert largest_first([3, 1, 2]) == [3, 2, 1]
    assert largest_first([]) == []
    assert largest_first([7]) == [7]
    assert largest_first([-1, -5, 0]) == [0, -1, -5]
    assert largest_first([2, 9, 2]) == [9, 2, 2]
    assert largest_first([1, 2, 3, 4]) == [4, 3, 2, 1]
    assert largest_first([10, -10, 5]) == [10, 5, -10]

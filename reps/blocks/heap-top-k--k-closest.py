"""Keep the k closest points in a max-heap

id: heap-top-k--k-closest
variant of: heap-top-k
order: 250
patterns: top-k
needs:
minutes: 5
problem: k-closest-points-to-origin

shape: Same size-k heap, but now you keep the k smallest, so the one to throw out is the largest: the heap must be a
max-heap. heapq only makes min-heaps, so push the negated distance; the farthest point then has the smallest key
and is the one popped.

key lines:
- `dist = x * x + y * y`: comparing squared distances orders the points the same as real ones, with no square root.
- `heapq.heappush(heap, (-dist, x, y))`: tuples compare by their first item, so the heap is ordered by distance,
  farthest on top.
- `if len(heap) > k: heapq.heappop(heap)` removes the farthest of k + 1, exactly as in the base.
- The answer is every point left in the heap, in any order: `for d, x, y in heap: res.append([x, y])`.

mistakes:
- Pasting the base and pushing `dist` as it is keeps the k farthest points, because a min-heap pops the closest
  one. Negate the distance to turn it into a max-heap.
- `abs(x) + abs(y)` is the walking distance on a grid, not the straight-line one: [3, 3] is closer than [0, 5], but
  it walks 6 against 5. Use `x * x + y * y`.
- Returning `heap` gives back the tuples `(-dist, x, y)`. Build the list of `[x, y]` pairs.
"""
import heapq


# --- task ---
def k_closest(points: list[list[int]], k: int) -> list[list[int]]:
    """points holds [x, y] pairs. Return the k points closest to the origin (0, 0) by straight-line distance, in any
    order. 1 <= k <= len(points), and no two points tie at the cutoff, so the answer is unique. Use a heap of size
    k. Example: [[1, 3], [-2, 2]] with k = 1 gives [[-2, 2]]."""
    heap = []
    for x, y in points:
        dist = x * x + y * y
        heapq.heappush(heap, (-dist, x, y))
        if len(heap) > k:
            heapq.heappop(heap)
    res = []
    for d, x, y in heap:
        res.append([x, y])
    return res


if __name__ == "__main__":
    assert sorted(k_closest([[1, 3], [-2, 2]], 1)) == [[-2, 2]]
    assert sorted(k_closest([[3, 3], [5, -1], [-2, 4]], 2)) == [[-2, 4], [3, 3]]
    assert sorted(k_closest([[0, 0]], 1)) == [[0, 0]]
    assert sorted(k_closest([[1, 1], [2, 2], [3, 3]], 3)) == [[1, 1], [2, 2], [3, 3]]  # k = len(points): all
    assert sorted(k_closest([[3, 3], [0, 5]], 1)) == [[3, 3]]  # 18 < 25, though 3 + 3 > 0 + 5
    assert sorted(k_closest([[-5, 0], [4, 0], [0, -3], [1, 1]], 2)) == [[0, -3], [1, 1]]
    assert sorted(k_closest([[2, 2], [2, 2], [9, 9]], 2)) == [[2, 2], [2, 2]]  # repeated points
    assert sorted(k_closest([[10, 0], [0, 1], [-1, 0], [6, 6]], 2)) == [[-1, 0], [0, 1]]

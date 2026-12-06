"""Easiest path across a grid with Dijkstra

id: dijkstra--min-effort
variant of: dijkstra
order: 350
patterns: dijkstra
needs: heap-top-k, graph-build
minutes: 7
problem: path-with-minimum-effort

shape: Same heap loop, but the graph is a grid (each cell joined to its four neighbors, no adjacency list to
build), and a path's cost is its single hardest step, not the sum of its steps. So the cost of reaching a
neighbor is the larger of the cost so far and this step's height difference. Stop as soon as the bottom-right
cell comes off the heap: that first pop is its best.

key lines:
- `minHeap = [(0, 0, 0)]` holds (effort so far, row, column), with the effort first so the heap orders by it.
- `newEffort = max(effort, abs(heights[r][c] - heights[nr][nc]))` takes the place of the base's `w1 + w2`.
- `if r == ROWS - 1 and c == COLS - 1: return effort` on the pop, not on the push.

mistakes:
- Pasting the base's `w1 + w2` adds up the steps, which gives the path with the least total climbing, not the
  one whose worst step is smallest. Combine with `max`.
- Returning when the target is pushed instead of popped locks in the first route that reaches it, which isn't
  always the easiest: in [[1, 1], [4, 5]] the first push of the bottom-right cell costs 4 (from the top-right 1),
  but the path through the 4 costs only 3.
- Without `abs`, a step downhill counts as negative effort, so `max` ignores it: [[5, 1]] needs effort 4, not 0.
"""
import heapq


# --- task ---
def minimum_effort_path(heights: list[list[int]]) -> int:
    """heights is a non-empty grid of heights. You walk from the top-left cell to the bottom-right cell, stepping up,
    down, left or right. A path's effort is the largest height difference between two cells next to each other on
    it. Return the smallest effort of any path. Example: [[1, 2, 2], [3, 8, 2], [5, 3, 5]] gives 2."""
    ROWS, COLS = len(heights), len(heights[0])
    minHeap = [(0, 0, 0)]
    visit = set()
    directions = [[1, 0], [-1, 0], [0, 1], [0, -1]]
    while minHeap:
        effort, r, c = heapq.heappop(minHeap)
        if (r, c) in visit:
            continue
        visit.add((r, c))
        if r == ROWS - 1 and c == COLS - 1:
            return effort
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if nr < 0 or nc < 0 or nr == ROWS or nc == COLS or (nr, nc) in visit:
                continue
            newEffort = max(effort, abs(heights[r][c] - heights[nr][nc]))
            heapq.heappush(minHeap, (newEffort, nr, nc))


if __name__ == "__main__":
    assert minimum_effort_path([[1, 2, 2], [3, 8, 2], [5, 3, 5]]) == 2
    assert minimum_effort_path([[1, 2, 3], [3, 8, 4], [5, 3, 5]]) == 1
    assert minimum_effort_path([[1]]) == 0  # already there
    assert minimum_effort_path([[1, 1], [4, 5]]) == 3  # the first route to reach the end isn't the easiest
    assert minimum_effort_path([[5, 1]]) == 4  # a step down is effort too
    assert minimum_effort_path([[1, 10, 6, 7, 9, 10, 4, 9]]) == 9  # one row: the worst step on the only path
    assert minimum_effort_path([[1, 2, 1, 1, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1],
                                [1, 1, 1, 2, 1]]) == 0  # a long winding path of flat steps
    assert minimum_effort_path([[1, 3, 5, 7], [9, 9, 9, 2]]) == 5  # every path ends with a big step

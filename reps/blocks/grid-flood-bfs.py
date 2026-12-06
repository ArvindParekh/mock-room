"""Flood fill a grid, by BFS

id: grid-flood-bfs
twin of: grid-dfs
order: 291
patterns: grid-dfs, bfs
needs: grid-dfs
minutes: 5
problem: number-of-islands

why here: A recursive flood on a 300 by 300 island goes 90,000 calls deep; Python stops at 1,000. You'll need BFS
for fewest-steps problems like Rotting Oranges.

shape: The scan is the DFS version's, line for line; only the flood changes. Instead of recursing into the four
neighbors, put the start cell in a queue and keep taking cells off the front: every land neighbor you haven't seen
gets marked and pushed. When the queue is empty the island is flooded.

key lines:
- `q = deque([(r, c)])` with `visit.add((r, c))` right beside it: the start goes in already marked.
- `row, col = q.popleft()` takes the oldest cell. `q.pop()` (the newest) would make it an iterative DFS, and the
  count would still be right: counting only needs every cell of the island reached once, in any order. Order only
  matters when the question is the fewest steps, and then it has to be BFS.
- The bounds check moves. In the DFS it's the first line of the call (a call off the grid returns); here it's on
  each neighbor before you push it: `0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] == "1" and (nr, nc) not in
  visit`.
- `visit.add((nr, nc))` and `q.append((nr, nc))` together: mark a cell when it goes into the queue, not when it
  comes out.

mistakes:
- `deque((r, c))` is a queue of two separate numbers, r and c, not one cell. Wrap the cell in a list:
  `deque([(r, c)])`.
- Marking a cell when you pop it instead of when you push it lets two neighbors queue the same cell before either
  is popped. The island count survives that; the work doesn't (a big island queues cells many times over), and on
  a fewest-steps problem the answer goes wrong.
- Not marking the start cell: its first neighbor pushes it straight back.
- `nr, nc = row + dr, col + dc`, new names: writing `row, col = row + dr, col + dc` moves the cell you're expanding,
  so the next direction starts from the wrong place.
- A list with `q.pop(0)` gives the right answer but shifts the whole list on every pop. `deque.popleft()` doesn't.
"""
from collections import deque


# --- task ---
def num_islands(grid: list[list[str]]) -> int:
    """Count the islands: groups of "1" cells joined up, down, left or right. "0" is water. The grid is non-empty.
    Flood each island with BFS, a queue, not with recursion."""
    ROWS, COLS = len(grid), len(grid[0])
    visit = set()

    def bfs(r, c):
        q = deque([(r, c)])
        visit.add((r, c))
        while q:
            row, col = q.popleft()
            for dr, dc in [[1, 0], [-1, 0], [0, 1], [0, -1]]:
                nr, nc = row + dr, col + dc
                if 0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] == "1" and (nr, nc) not in visit:
                    visit.add((nr, nc))
                    q.append((nr, nc))

    islands = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == "1" and (r, c) not in visit:
                bfs(r, c)
                islands += 1
    return islands


if __name__ == "__main__":
    assert num_islands([["1"]]) == 1
    assert num_islands([["0"]]) == 0
    assert num_islands([["1", "1"], ["1", "1"]]) == 1
    assert num_islands([["1", "0", "1"], ["0", "1", "0"], ["1", "0", "1"]]) == 5  # diagonals don't join
    assert num_islands([["1", "1", "0", "0", "0"], ["1", "1", "0", "0", "0"], ["0", "0", "1", "0", "0"],
                        ["0", "0", "0", "1", "1"]]) == 3
    assert num_islands([["1", "0", "1", "1", "1"]]) == 2  # one row
    assert num_islands([["1"], ["1"], ["0"], ["1"]]) == 2  # one column
    assert num_islands([["1", "1", "1"], ["0", "1", "0"], ["1", "1", "1"]]) == 1  # a winding island
    assert num_islands([["1", "1", "1"], ["1", "0", "1"], ["1", "1", "1"]]) == 1  # a ring: the queue meets itself

"""Spread through a grid by levels

id: grid-bfs
order: 300
patterns: bfs, grid-dfs
needs: grid-dfs, level-order
minutes: 7
problem: rotting-oranges

shape: Put every rotten orange in the queue before you start, so they all spread at once. Each pass of the outer
loop empties exactly one level of the queue, which is one minute; count the fresh oranges and stop when none are
left.

key lines:
- `for i in range(len(q)):` takes only the cells that were in the queue when this minute began, so cells rotted
  during the minute wait for the next one.
- `grid[nr][nc] = 2` and `fresh -= 1` happen right when the neighbor is pushed, which also marks it as seen.
- `while q and fresh > 0:` stops once nothing fresh is left, so no extra minute is counted after the last fresh orange rots.
- `return time if fresh == 0 else -1`: a fresh orange no rotten one can reach means it's impossible.
- Why a queue and not a DFS: BFS reaches cells in order of distance, so the level a cell is reached in is its
  minute. A DFS runs down one long path first and can reach a near orange the long way round, so the minutes come
  out wrong. Counting islands, either works; fewest steps, only BFS.

mistakes:
- Mark a cell (here: make it rotten) when you push it onto the queue, not when you pop it. Marking on pop lets two
  rotten neighbors queue the same orange twice, and `fresh` drops below zero.
- `for r in rows` fails because the row count is an int. Loop over `range(ROWS)`.
- Writing `r, c = r + dr, c + dc` inside the direction loop moves the cell you're expanding, so the next direction
  starts from the wrong place. Use new names: `nr, nc = r + dr, c + dc`.
- Count only minutes that rotted something. Looping `while q` without `fresh > 0` adds one extra minute for the
  last level, and a grid with no fresh oranges (or no oranges) must give 0.
"""
from collections import deque


# --- task ---
def oranges_rotting(grid: list[list[int]]) -> int:
    """Each cell is 0 (empty), 1 (fresh orange) or 2 (rotten orange). Every minute, each rotten orange rots the fresh
    oranges up, down, left and right of it. Return the minutes until no fresh orange is left, or -1 if some never
    rot. The grid is non-empty. Example: [[2, 1, 1], [1, 1, 0], [0, 1, 1]] gives 4."""
    ROWS, COLS = len(grid), len(grid[0])
    q = deque()
    fresh = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == 1:
                fresh += 1
            if grid[r][c] == 2:
                q.append((r, c))

    time = 0
    directions = [[1, 0], [-1, 0], [0, 1], [0, -1]]
    while q and fresh > 0:
        for i in range(len(q)):
            r, c = q.popleft()
            for dr, dc in directions:
                nr, nc = r + dr, c + dc
                if nr < 0 or nc < 0 or nr == ROWS or nc == COLS or grid[nr][nc] != 1:
                    continue
                grid[nr][nc] = 2
                q.append((nr, nc))
                fresh -= 1
        time += 1
    return time if fresh == 0 else -1


if __name__ == "__main__":
    assert oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]) == 4
    assert oranges_rotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]) == -1  # bottom-left orange is cut off
    assert oranges_rotting([[0, 2]]) == 0  # nothing fresh to rot
    assert oranges_rotting([[0]]) == 0  # no oranges at all
    assert oranges_rotting([[1]]) == -1  # fresh with no rotten one
    assert oranges_rotting([[2, 2], [2, 2]]) == 0  # all rotten already
    assert oranges_rotting([[2, 1, 1, 1, 2]]) == 2  # two sources spread at the same time
    assert oranges_rotting([[2, 1], [1, 1]]) == 2  # the corner orange is reached by two rotten ones
    assert oranges_rotting([[2, 1, 1], [1, 1, 1], [1, 1, 1]]) == 4
    assert oranges_rotting([[2], [1], [1], [1]]) == 3  # one column

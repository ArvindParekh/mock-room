"""Distance from every cell to the nearest zero

id: grid-bfs--01-matrix
variant of: grid-bfs
order: 300
patterns: bfs, grid-dfs
needs: grid-dfs, level-order
minutes: 6
problem: 01-matrix

shape: Same multi-source BFS, but the answer is a whole grid of distances instead of one number. Every 0 starts in
the queue at distance 0, like every rotten orange at once, and each cell's distance is written the moment it is
first reached: one more than the cell it was reached from.

key lines:
- `dist = [[-1] * COLS for r in range(ROWS)]`: a separate grid of answers, where -1 means "not reached yet".
- Every 0 gets `dist[r][c] = 0` and joins the queue before the BFS starts.
- `dist[nr][nc] = dist[r][c] + 1` when the neighbor is pushed: its distance comes from the cell that reached it,
  so no minute counter or level loop is needed.
- `or dist[nr][nc] != -1` in the skip test: a cell that already has a distance was reached sooner.

mistakes:
- Pasting the base's minute counter and writing `dist[nr][nc] = time` is off by one: `time` goes up only after a
  whole level is done, so the cells next to a 0 get 0. Take the distance from the cell you came from,
  `dist[r][c] + 1`.
- Using `mat` itself to mark seen cells mixes up two meanings of 1: "not reached yet" and "distance 1". A cell at
  distance 1 still looks unreached, and a neighbor overwrites it with 2. Keep the answers in their own grid.
- Running a separate BFS from each 1 to find its nearest 0 gives right answers but repeats the search for every
  cell: a 100 x 100 grid of 1s with one 0 takes about a hundred million steps. Start from all the 0s at once.
"""
from collections import deque


# --- task ---
def update_matrix(mat: list[list[int]]) -> list[list[int]]:
    """mat is a non-empty grid of 0s and 1s with at least one 0. Return a grid of the same size where each cell
    holds its distance to the nearest 0, counting steps up, down, left or right. Example: [[0, 0, 0], [0, 1, 0],
    [1, 1, 1]] gives [[0, 0, 0], [0, 1, 0], [1, 2, 1]]."""
    ROWS, COLS = len(mat), len(mat[0])
    dist = [[-1] * COLS for r in range(ROWS)]
    q = deque()
    for r in range(ROWS):
        for c in range(COLS):
            if mat[r][c] == 0:
                dist[r][c] = 0
                q.append((r, c))

    directions = [[1, 0], [-1, 0], [0, 1], [0, -1]]
    while q:
        r, c = q.popleft()
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if nr < 0 or nc < 0 or nr == ROWS or nc == COLS or dist[nr][nc] != -1:
                continue
            dist[nr][nc] = dist[r][c] + 1
            q.append((nr, nc))
    return dist


if __name__ == "__main__":
    assert update_matrix([[0, 0, 0], [0, 1, 0], [1, 1, 1]]) == [[0, 0, 0], [0, 1, 0], [1, 2, 1]]
    assert update_matrix([[0]]) == [[0]]
    assert update_matrix([[0, 0], [0, 0]]) == [[0, 0], [0, 0]]  # nothing to fill in
    assert update_matrix([[0, 1, 1, 1]]) == [[0, 1, 2, 3]]  # one row
    assert update_matrix([[1], [1], [0], [1]]) == [[2], [1], [0], [1]]  # one column
    assert update_matrix([[1, 1, 1], [1, 0, 1], [1, 1, 1]]) == [[2, 1, 2], [1, 0, 1], [2, 1, 2]]
    assert update_matrix([[0, 1, 1, 1, 0]]) == [[0, 1, 2, 1, 0]]  # two zeros spread at the same time
    assert update_matrix([[1, 1, 1], [1, 1, 1], [1, 1, 0]]) == [[4, 3, 2], [3, 2, 1], [2, 1, 0]]
    # big: fast only when the search starts from all the 0s at once
    assert update_matrix([[1] * 100 for r in range(99)] + [[1] * 99 + [0]])[0][0] == 198

"""Shortest path through a grid, in eight directions

id: grid-bfs--shortest-path
variant of: grid-bfs
order: 300
patterns: bfs, grid-dfs
needs: grid-dfs, level-order
minutes: 7
problem: shortest-path-in-binary-matrix

shape: Same level-by-level BFS, but from one start cell toward one target, moving in eight directions (diagonals
too), and the answer is the level at which the target comes off the queue. BFS reaches every cell by the fewest
steps first, so the first time you pop the target, its level is the shortest path.

key lines:
- `if grid[0][0] == 1 or grid[N - 1][N - 1] == 1: return -1`: a blocked start or end has no path at all.
- `directions` has eight pairs: the four of the base plus `[1, 1], [1, -1], [-1, 1], [-1, -1]`.
- `length = 1` because the path's length counts cells, and the start cell is already one.
- `if r == N - 1 and c == N - 1: return length` right after the pop: the target's level is the answer.

mistakes:
- Pasting the base's four directions misses the diagonal moves: [[0, 1], [1, 0]] has the path of 2 cells
  corner to corner, but four directions report -1. List all eight.
- Starting the count at 0, as the base's `time` does, gives the number of moves, one less than the number of
  cells on the path. A 1 x 1 grid [[0]] is a path of length 1.
- Without the check on the start cell, a blocked start still goes in the queue: [[1]] returns 1 instead of -1.
"""
from collections import deque


# --- task ---
def shortest_path_binary_matrix(grid: list[list[int]]) -> int:
    """grid is n x n (n >= 1), each cell 0 (open) or 1 (blocked). A path goes from the top-left cell to the
    bottom-right cell through open cells only, each step to one of the 8 cells around (diagonals included). Return
    the number of cells on the shortest such path, or -1 if there is none. Example: [[0, 1], [1, 0]] gives 2."""
    N = len(grid)
    if grid[0][0] == 1 or grid[N - 1][N - 1] == 1:
        return -1

    q = deque([(0, 0)])
    visit = {(0, 0)}
    length = 1
    directions = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]
    while q:
        for i in range(len(q)):
            r, c = q.popleft()
            if r == N - 1 and c == N - 1:
                return length
            for dr, dc in directions:
                nr, nc = r + dr, c + dc
                if nr < 0 or nc < 0 or nr == N or nc == N or grid[nr][nc] == 1 or (nr, nc) in visit:
                    continue
                visit.add((nr, nc))
                q.append((nr, nc))
        length += 1
    return -1


if __name__ == "__main__":
    assert shortest_path_binary_matrix([[0, 1], [1, 0]]) == 2  # only the diagonal step works
    assert shortest_path_binary_matrix([[0, 0, 0], [1, 1, 0], [1, 1, 0]]) == 4
    assert shortest_path_binary_matrix([[0, 0, 0], [0, 0, 0], [0, 0, 0]]) == 3  # straight down the diagonal
    assert shortest_path_binary_matrix([[0]]) == 1  # the start is the end
    assert shortest_path_binary_matrix([[1]]) == -1  # blocked start
    assert shortest_path_binary_matrix([[1, 0, 0], [1, 1, 0], [1, 1, 0]]) == -1
    assert shortest_path_binary_matrix([[0, 0], [0, 1]]) == -1  # blocked end
    assert shortest_path_binary_matrix([[0, 1, 1], [1, 1, 1], [1, 1, 0]]) == -1  # walled off
    assert shortest_path_binary_matrix([[0, 1, 0, 0, 0], [0, 1, 0, 1, 0], [0, 1, 0, 1, 0], [0, 1, 0, 1, 0],
                                        [0, 0, 0, 1, 0]]) == 13  # a winding path that cuts corners

"""Count the paths around obstacles

id: dp-grid--obstacles
variant of: dp-grid
order: 400
patterns: dp-grid
needs: dp-1d
minutes: 5
problem: unique-paths-ii

shape: Same count, the cell above plus the cell to the left, but a blocked cell has 0 paths, and that breaks the
base's free border: on the top row, every cell past an obstacle can't be reached at all, so the border can't start
as all 1s. Start from an imaginary row of 0s with a single 1 above the start, and send every cell, borders included,
through the same rule.

key lines:
- `row = [0] * COLS` then `row[0] = 1`: a row above the grid that leads only into the start cell. With it,
  `for r in range(ROWS)` handles the real top row like any other row, and the start gets its 1 path from above.
- `if grid[r][c] == 1: continue` leaves a blocked cell at 0, so nothing to its right or below it counts a path
  through it.
- `new_row[c] = row[c]` then `if c > 0: new_row[c] += new_row[c - 1]`: from above always, from the left when there
  is a left. The left column gets no free 1 either: a cell under an obstacle gets 0 from above.

mistakes:
- Pasting the base with an obstacle check only in its inner loop keeps the free 1s on the borders: on
  [[0, 1], [0, 0]] the top-right cell is blocked but still starts as 1, and it returns 2 instead of 1.
- Forgetting that the start or the end can be blocked: [[1]] and [[0, 0], [0, 1]] have 0 paths. The `continue` on a
  blocked start leaves it at 0 too, so no special case is needed.
- Treating the 1s in grid as path counts (no obstacle check): a blocked cell then lets paths through it.
"""


# --- task ---
def unique_paths_with_obstacles(grid: list[list[int]]) -> int:
    """grid is a non-empty grid where 1 is an obstacle and 0 is open. A robot starts at the top-left cell, moves only
    right or down and can't enter an obstacle. Return how many different paths take it to the bottom-right cell (0
    if there are none, including when the start or the end is blocked). Example: [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    -> 2."""
    ROWS, COLS = len(grid), len(grid[0])
    row = [0] * COLS
    row[0] = 1
    for r in range(ROWS):
        new_row = [0] * COLS
        for c in range(COLS):
            if grid[r][c] == 1:
                continue
            new_row[c] = row[c]
            if c > 0:
                new_row[c] += new_row[c - 1]
        row = new_row
    return row[-1]


if __name__ == "__main__":
    assert unique_paths_with_obstacles([[0, 0, 0], [0, 1, 0], [0, 0, 0]]) == 2
    assert unique_paths_with_obstacles([[0, 1], [0, 0]]) == 1  # an obstacle on the top row
    assert unique_paths_with_obstacles([[0, 0], [1, 0]]) == 1  # an obstacle in the left column
    assert unique_paths_with_obstacles([[0]]) == 1
    assert unique_paths_with_obstacles([[1]]) == 0  # the start is blocked
    assert unique_paths_with_obstacles([[0, 0], [0, 1]]) == 0  # the end is blocked
    assert unique_paths_with_obstacles([[0, 0, 1, 0]]) == 0  # one row, cut in two
    assert unique_paths_with_obstacles([[0], [1], [0]]) == 0
    assert unique_paths_with_obstacles([[0] * 7 for r in range(3)]) == 28  # no obstacles: the base's answer
    assert unique_paths_with_obstacles([[0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [1, 0, 0, 0]]) == 3

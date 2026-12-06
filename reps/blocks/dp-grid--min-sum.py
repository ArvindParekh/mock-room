"""Cheapest path through a grid of costs

id: dp-grid--min-sum
variant of: dp-grid
order: 400
patterns: dp-grid
needs: dp-1d
minutes: 5
problem: minimum-path-sum

shape: Same walk, right or down, but each cell has a cost and you want the cheapest path, so a cell's best is its own
cost plus the cheaper of the cell above and the cell to its left: `min` where the base had `+`. The top row and the
left column still have only one way in, but that way pays every cell on it, so they're running sums, not 1s.

key lines:
- `row[c] = row[c - 1] + grid[0][c]` builds the top row: the only way there is right along it, paying each cell.
  This replaces the base's `row = [1] * n`.
- `new_row[0] = row[0] + grid[r][0]`: the left column, the cell above plus this cell. This replaces the base's
  `new_row = [1] * n`.
- `new_row[c] = grid[r][c] + min(new_row[c - 1], row[c])`: the recurrence, this cell's cost on top of the cheaper
  way in, from the left (this row) or from above (the previous row).

mistakes:
- Pasting the base's recurrence with `+` adds up the costs of all paths instead of choosing one. A path takes one way
  into each cell, so take the `min` of the two and add the cell's own cost once.
- Starting the top row as the costs themselves (`row = grid[0][:]`) forgets everything paid on the way: on
  [[1, 2, 3]] the end cell says 3, but the path pays 1 + 2 + 3 = 6.
- Setting the left column to `grid[r][0]` alone forgets the cells above it: on [[1], [2], [3]] it says 3 instead of
  6.
- Greedy, stepping to the cheaper neighbor each time: on [[1, 2, 8], [5, 9, 9], [1, 1, 1]] the cheap first step right
  leads along the expensive top row (21), but going down first costs 9. Only the table compares whole paths.
"""


# --- task ---
def min_path_sum(grid: list[list[int]]) -> int:
    """grid is a non-empty grid of costs (all >= 0). Starting at the top-left cell and moving only right or down,
    return the smallest total cost of a path to the bottom-right cell, counting every cell on the path, both ends
    included. Example: [[1, 3, 1], [1, 5, 1], [4, 2, 1]] -> 7 (1, 3, 1, 1, 1)."""
    ROWS, COLS = len(grid), len(grid[0])
    row = [0] * COLS
    row[0] = grid[0][0]
    for c in range(1, COLS):
        row[c] = row[c - 1] + grid[0][c]
    for r in range(1, ROWS):
        new_row = [0] * COLS
        new_row[0] = row[0] + grid[r][0]
        for c in range(1, COLS):
            new_row[c] = grid[r][c] + min(new_row[c - 1], row[c])
        row = new_row
    return row[-1]


if __name__ == "__main__":
    assert min_path_sum([[1, 3, 1], [1, 5, 1], [4, 2, 1]]) == 7
    assert min_path_sum([[1, 2, 3], [4, 5, 6]]) == 12
    assert min_path_sum([[5]]) == 5
    assert min_path_sum([[1, 2, 3]]) == 6  # one row: every cell on it is paid
    assert min_path_sum([[1], [2], [3]]) == 6  # one column
    assert min_path_sum([[1, 2, 8], [5, 9, 9], [1, 1, 1]]) == 9  # the cheaper first step loses
    assert min_path_sum([[0, 0], [0, 0]]) == 0
    assert min_path_sum([[1, 100, 100], [1, 100, 100], [1, 1, 1]]) == 5  # down the left column, then right

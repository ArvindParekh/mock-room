"""Count the paths through a grid

id: dp-grid
order: 400
patterns: dp-grid
needs: dp-1d
minutes: 4
problem: unique-paths

shape: You only move right or down, so to land on a cell your last move came from the cell above it or the cell to
its left, and its path count is theirs added together: Climbing Stairs on a grid. Build the counts one row at a time
from the row above.

key lines:
- `row = [1] * n` is the top row: there's one way to reach each cell in it, by moving right the whole way. Each
  `new_row` also starts as all 1s, which takes care of the left column (down the whole way).
- `new_row[j] = new_row[j - 1] + row[j]` is the recurrence: the cell to the left in this row plus the cell above,
  from the previous row.
- Only the previous row is kept, so memory is O(n) instead of a full m by n table.

mistakes:
- Off by one on the grid size: the first row already exists, so `for i in range(1, m)` adds the other m - 1 rows and
  `range(1, n)` fills columns 1 to n - 1. Looping `range(m)` builds one row too many, and a 1 by 5 grid gives 5
  instead of 1.
- Forgetting that the first row and first column are all 1: `new_row = [0] * n` leaves the left column at 0, which
  drops every path that comes straight down the left edge, so a 3 by 2 grid gives 1 instead of 3.
"""


# --- task ---
def unique_paths(m: int, n: int) -> int:
    """A robot starts at the top-left cell of an m-row by n-column grid (m, n >= 1) and moves only right or down.
    Return how many different paths take it to the bottom-right cell. Example: m = 3, n = 2 -> 3."""
    row = [1] * n
    for i in range(1, m):
        new_row = [1] * n
        for j in range(1, n):
            new_row[j] = new_row[j - 1] + row[j]
        row = new_row
    return row[-1]


if __name__ == "__main__":
    assert unique_paths(3, 7) == 28
    assert unique_paths(3, 2) == 3
    assert unique_paths(1, 1) == 1
    assert unique_paths(1, 5) == 1  # one row: right the whole way
    assert unique_paths(5, 1) == 1  # one column: down the whole way
    assert unique_paths(2, 2) == 2
    assert unique_paths(7, 3) == 28  # swapping m and n gives the same count
    assert unique_paths(10, 10) == 48620
    assert unique_paths(23, 12) == 193536720

"""Flood fill a grid, by DFS

id: grid-dfs
order: 290
patterns: grid-dfs
needs: tree-depth
minutes: 5
problem: number-of-islands

shape: Scan every cell once. Land you haven't seen yet is a new island: count it, then flood the whole island so
it's never counted again.

key lines:
- `for r in range(ROWS): for c in range(COLS):` is the scan. The count goes up here, never inside the flood.
- The flood's first line is its whole base case: off the grid, water, or already seen means stop. Check the bounds
  before you index `grid[r][c]`: past the bottom or right edge it crashes, and past the top or left it quietly wraps
  around, because `grid[-1]` is the last row.
- `visit.add((r, c))` before the four recursive calls, so no cell is entered twice.

mistakes:
- `visit.add(r, c)` raises a TypeError: `add` takes one item, so store the tuple `(r, c)`.
- `for r in ROWS` fails because `ROWS` is an int. Loop over `range(ROWS)`.
- Counting every "1" instead of every flood: an all-land grid is one island, not ROWS * COLS.
"""


# --- task ---
def num_islands(grid: list[list[str]]) -> int:
    """Count the islands: groups of "1" cells joined up, down, left or right. "0" is water. The grid is non-empty."""
    ROWS, COLS = len(grid), len(grid[0])
    visit = set()

    def dfs(r, c):
        if r < 0 or c < 0 or r == ROWS or c == COLS or grid[r][c] != "1" or (r, c) in visit:
            return
        visit.add((r, c))
        dfs(r + 1, c)
        dfs(r - 1, c)
        dfs(r, c + 1)
        dfs(r, c - 1)

    islands = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == "1" and (r, c) not in visit:
                dfs(r, c)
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

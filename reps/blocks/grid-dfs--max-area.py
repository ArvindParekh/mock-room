"""Find the biggest island

id: grid-dfs--max-area
variant of: grid-dfs
order: 290
patterns: grid-dfs
needs: tree-depth
minutes: 5
problem: max-area-of-island

shape: Same scan and flood as Number of Islands, but the flood returns how many cells it covered, and the answer is
the biggest flood instead of the number of floods. A cell's area is 1 for itself plus whatever the floods into its
four neighbors return, and a cell that stops the flood (off the grid, water, already seen) adds 0.

key lines:
- `return 0` in the base case, where the base had a bare `return`: a stopped flood still has to hand back a number,
  because the caller adds it up.
- `return 1 + dfs(r + 1, c) + dfs(r - 1, c) + dfs(r, c + 1) + dfs(r, c - 1)`: this cell plus everything reached
  from it.
- `area = max(area, dfs(r, c))` in the scan takes the place of `islands += 1`.

mistakes:
- Pasting the base unchanged counts the islands: two islands of 3 and 4 cells give 2, not 4. The flood itself has
  to return a size, so every way out of `dfs` returns a number.
- A bare `return` in the base case returns None, and `1 + None` raises a TypeError. Return 0.
- Calling the four neighbors on their own lines, as the base does, floods the island but throws away their sizes,
  so every island reports 1. Add their results into the return.
- This grid holds the numbers 0 and 1, not the strings "0" and "1". Copying `grid[r][c] != "1"` from the base is
  True for every cell, so nothing floods and the answer is always 0.
"""


# --- task ---
def max_area_of_island(grid: list[list[int]]) -> int:
    """Each cell is 1 (land) or 0 (water), and an island is a group of land cells joined up, down, left or right.
    Return the number of cells in the biggest island, or 0 if there is no land. The grid is non-empty."""
    ROWS, COLS = len(grid), len(grid[0])
    visit = set()

    def dfs(r, c):
        if r < 0 or c < 0 or r == ROWS or c == COLS or grid[r][c] != 1 or (r, c) in visit:
            return 0
        visit.add((r, c))
        return 1 + dfs(r + 1, c) + dfs(r - 1, c) + dfs(r, c + 1) + dfs(r, c - 1)

    area = 0
    for r in range(ROWS):
        for c in range(COLS):
            area = max(area, dfs(r, c))
    return area


if __name__ == "__main__":
    assert max_area_of_island([[1]]) == 1
    assert max_area_of_island([[0]]) == 0
    assert max_area_of_island([[0, 0], [0, 0]]) == 0  # no land at all
    assert max_area_of_island([[1, 1], [1, 1]]) == 4
    assert max_area_of_island([[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1], [0, 0, 0, 1]]) == 4  # islands of 3 and 4
    assert max_area_of_island([[1, 0, 1], [0, 1, 0], [1, 0, 1]]) == 1  # diagonals don't join
    assert max_area_of_island([[1, 1, 1], [0, 1, 0], [1, 1, 1]]) == 7  # a winding island
    assert max_area_of_island([[1, 0, 1, 1, 1]]) == 3  # one row
    assert max_area_of_island([[1], [1], [0], [1]]) == 2  # one column

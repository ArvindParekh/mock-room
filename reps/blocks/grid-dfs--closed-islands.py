"""Count the islands that don't touch the edge

id: grid-dfs--closed-islands
variant of: grid-dfs
order: 290
patterns: grid-dfs
needs: tree-depth
minutes: 6
problem: number-of-closed-islands

shape: Same scan and flood, but an island counts only if it never reaches the edge of the grid, so the flood has to
report back whether it ran off the grid. The base case splits in two: stepping off the grid returns False (the
island is open), and water or a seen cell returns True (this way is closed). A cell is closed only if all four of
its directions are.

key lines:
- `if r < 0 or c < 0 or r == ROWS or c == COLS: return False` is the new half of the base case: the land touched
  the edge.
- `if grid[r][c] == 1 or (r, c) in visit: return True`: water and seen cells don't open the island.
- `down = dfs(r + 1, c)` and the three lines after it run all four floods before `return down and up and right and
  left` combines them, so the whole island is always flooded.
- `if dfs(r, c): res += 1` in the scan counts only closed islands.

mistakes:
- Pasting the base counts every island, including the ones touching the edge. The base's single "stop" case can't
  tell the edge from water, so split it: off the grid is False, water or seen is True.
- `return dfs(r + 1, c) and dfs(r - 1, c) and ...` stops at the first False, so the rest of the island is never
  flooded. The scan later finds those unseen cells and counts them as a new, closed island. Call all four first,
  then combine.
- In this grid 0 is land and 1 is water, the reverse of Number of Islands. Flooding the 1s floods the sea.
"""


# --- task ---
def closed_island(grid: list[list[int]]) -> int:
    """Each cell is 0 (land) or 1 (water). An island is a group of land cells joined up, down, left or right, and
    it is closed if none of its cells is on the edge of the grid. Return the number of closed islands. The grid is
    non-empty. Example: [[1, 1, 1], [1, 0, 1], [1, 1, 1]] gives 1."""
    ROWS, COLS = len(grid), len(grid[0])
    visit = set()

    def dfs(r, c):
        if r < 0 or c < 0 or r == ROWS or c == COLS:
            return False
        if grid[r][c] == 1 or (r, c) in visit:
            return True
        visit.add((r, c))
        down = dfs(r + 1, c)
        up = dfs(r - 1, c)
        right = dfs(r, c + 1)
        left = dfs(r, c - 1)
        return down and up and right and left

    res = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == 0 and (r, c) not in visit:
                if dfs(r, c):
                    res += 1
    return res


if __name__ == "__main__":
    assert closed_island([[1, 1, 1], [1, 0, 1], [1, 1, 1]]) == 1
    assert closed_island([[0]]) == 0  # land on the edge
    assert closed_island([[1]]) == 0
    assert closed_island([[0, 0, 0], [0, 1, 0], [0, 0, 0]]) == 0  # a ring of land along the edge
    assert closed_island([[1, 1, 1, 1, 1], [1, 0, 1, 0, 1], [1, 1, 1, 1, 1], [0, 0, 1, 0, 1],
                          [1, 1, 1, 1, 1]]) == 3  # the island at the left edge doesn't count
    assert closed_island([[1, 1, 1, 1], [1, 0, 1, 1], [1, 1, 0, 1], [1, 1, 1, 1]]) == 2  # diagonals don't join
    # the flood reaches the bottom edge first, but the rest of the island must still be flooded
    assert closed_island([[1, 1, 1, 1, 1], [1, 0, 0, 0, 1], [1, 0, 1, 0, 1], [1, 0, 1, 1, 1],
                          [1, 0, 1, 1, 1]]) == 0
    assert closed_island([[1, 1, 1, 1, 1, 1], [1, 0, 0, 1, 0, 1], [1, 0, 1, 1, 0, 1], [1, 1, 1, 0, 0, 1],
                          [1, 1, 1, 1, 1, 1]]) == 2  # two closed islands with winding shapes

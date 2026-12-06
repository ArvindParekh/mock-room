"""Fill a square in a spiral

id: grid-walk--fill
variant of: grid-walk
order: 461
patterns: matrix
needs: grid-walk
minutes: 6
problem: spiral-matrix-ii

shape: The same walk, writing instead of reading. Start from an n by n grid of zeros and write 1, 2, 3 ... as you
go. The grid now remembers what's been covered by itself: a cell that isn't 0 is taken, so `seen` goes away.

key lines:
- `grid = [[0] * n for _ in range(n)]`: one new list per row.
- `grid[r][c] = k` for `k` in `range(1, n * n + 1)`: the count that stops the walk is also the value written.
- `or grid[nr][nc]` in the turn check, after the bounds check: a nonzero cell is taken, and the bounds check has
  to come first or `grid[nr][nc]` reads off the end.

mistakes:
- `[[0] * n] * n` makes n names for one row: writing one cell writes the whole column.
- `range(n * n)` writes 0 to n*n - 1. The first cell then holds 0, and 0 also means "free", so the walk comes back
  into it.
- Putting `grid[nr][nc]` before the bounds check: an IndexError at the bottom row, and at the left wall `-1`
  quietly reads the far side.
"""


# --- task ---
def generate_matrix(n: int) -> list[list[int]]:
    """Return an n by n grid holding 1 to n*n in spiral order, starting at the top left and going right, then down,
    then left, then up, ring by ring. n >= 1."""
    grid = [[0] * n for _ in range(n)]
    dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    r = c = d = 0
    for k in range(1, n * n + 1):
        grid[r][c] = k
        nr, nc = r + dirs[d][0], c + dirs[d][1]
        if not (0 <= nr < n and 0 <= nc < n) or grid[nr][nc]:
            d = (d + 1) % 4
            nr, nc = r + dirs[d][0], c + dirs[d][1]
        r, c = nr, nc
    return grid


if __name__ == "__main__":
    assert generate_matrix(1) == [[1]]
    assert generate_matrix(2) == [[1, 2], [4, 3]]
    assert generate_matrix(3) == [[1, 2, 3], [8, 9, 4], [7, 6, 5]]
    assert generate_matrix(4) == [[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]]
    g = generate_matrix(5)
    assert g[2][2] == 25 and g[4] == [13, 12, 11, 10, 9]
    assert sorted(v for row in generate_matrix(6) for v in row) == list(range(1, 37))  # every number once

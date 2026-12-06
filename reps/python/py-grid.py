r"""Build a grid with separate rows

id: py-grid
order: 80
minutes: 1
why here: `[[0] * cols] * rows` puts the same row in every slot; this bites every DP table and visited grid.
signals: \[\[0\]\s*\*|\]\s*\*\s*rows|shares? (one|the same) row|nested lists?

shape: Build each row fresh inside a comprehension, so every row is its own list and changing one cell changes only
that cell.

key lines:
- `[[fill] * cols for _ in range(rows)]`: the comprehension runs `[fill] * cols` once per row, making a new list each
  time.

mistakes:
- `[[fill] * cols] * rows` copies the reference to one row `rows` times. Setting `grid[0][0] = 9` then changes the
  first cell of every row.
- `[[fill] * rows for _ in range(cols)]` swaps the sizes: you get cols rows of length rows. The outer loop counts rows.
"""


# --- task ---
def make_grid(rows: int, cols: int, fill: object) -> list[list]:
    """Return a rows x cols grid (a list of rows, each a list) with every cell set to fill. Each row must be its own
    list, so changing one cell changes only that cell. make_grid(2, 3, 0) -> [[0, 0, 0], [0, 0, 0]]."""
    return [[fill] * cols for _ in range(rows)]


if __name__ == "__main__":
    assert make_grid(2, 3, 0) == [[0, 0, 0], [0, 0, 0]]
    assert make_grid(1, 1, "x") == [["x"]]
    assert make_grid(3, 1, False) == [[False], [False], [False]]
    assert make_grid(0, 4, 0) == []
    g = make_grid(3, 2, 0)
    g[0][0] = 9
    assert g == [[9, 0], [0, 0], [0, 0]]  # only the one cell changed
    g2 = make_grid(2, 2, ".")
    g2[1][1] = "#"
    assert g2[0] == [".", "."]  # the other row is untouched

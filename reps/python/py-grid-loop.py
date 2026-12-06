r"""Visit every grid cell with ROWS and COLS

id: py-grid-loop
order: 430
minutes: 1.5
why here: Mixing `COLS` with `COL` or `ROW` with `ROWS` is a classic NameError in grid problems: name them once, use
them the same way.
signals: (?-i:\bROWS\b|\bCOLS\b|\bROW\b|\bCOL\b)|len\(grid\[0\]\)

shape: Name the sizes once, `ROWS, COLS = len(grid), len(grid[0])`, then loop rows on the outside and columns on
the inside.

key lines:
- `ROWS, COLS = len(grid), len(grid[0])`: the number of rows is the outer list's length, the number of columns one
  row's length.
- `for r in range(ROWS): for c in range(COLS):` then `grid[r][c]`, always row first.

mistakes:
- Writing `COL` or `ROW` anywhere after naming them `COLS` and `ROWS` raises a NameError. Use the exact names.
- Swapping the sizes, `for r in range(COLS)`, works on a square grid and fails on others: on a 1 by 3 grid it reads
  `grid[1]`, an IndexError.
- `for r in ROWS` raises a TypeError ("'int' object is not iterable"): ROWS is a number. Loop over `range(ROWS)`.
"""


# --- task ---
def count_value(grid: list[list[int]], v: int) -> int:
    """How many cells of grid equal v. The grid is non-empty and every row has the same length.
    Example: count_value([[1, 2], [2, 2]], 2) == 3."""
    ROWS, COLS = len(grid), len(grid[0])
    res = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == v:
                res += 1
    return res


if __name__ == "__main__":
    assert count_value([[1, 2], [2, 2]], 2) == 3
    assert count_value([[5]], 5) == 1
    assert count_value([[5]], 4) == 0
    assert count_value([[1, 0, 1]], 1) == 2  # one row, three columns
    assert count_value([[1], [1], [0]], 1) == 2  # three rows, one column
    assert count_value([[0, 0, 0], [0, 7, 0]], 0) == 5

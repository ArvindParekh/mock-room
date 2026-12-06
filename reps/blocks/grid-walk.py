"""Walk a grid in a spiral

id: grid-walk
order: 460
patterns: matrix
needs:
minutes: 6
problem: spiral-matrix

why here: A spiral drawn in `#` is a common easy practical question, and the walk is easy to get right in words and
wrong in code. It's the tool for any problem where something moves and turns: spirals, robots, snakes, a pen drawing a
picture.

shape: Do it the way a finger does it, and keep the finger's state in three variables: where it is (`r, c`), which
way it's heading (`d`, an index into four direction vectors), and what it has already covered. Each step: take the
cell, look one step ahead, and if that cell is off the grid or already taken, turn a quarter clockwise. Stop after
exactly `ROWS * COLS` cells, because that's how many there are.

key lines:
- `dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]`: right, down, left, up. Each entry is a quarter turn clockwise from
  the one before, so turning is just `d = (d + 1) % 4`.
- `nr, nc = r + dirs[d][0], c + dirs[d][1]`: the cell ahead, looked at before moving.
- `if not (0 <= nr < ROWS and 0 <= nc < COLS) or (nr, nc) in seen:` one rule covers both reasons to turn: the
  wall and the part already walked.
- `for _ in range(ROWS * COLS):` the stop condition is a count, not a check of the grid. After the last cell, the
  cell ahead can be off the grid, which is fine: it's never read.

mistakes:
- `dirs` in the wrong order (right, left, down, up): `% 4` turns you around instead of a quarter turn, and the walk
  goes back along the row it just did.
- Turning, then not recomputing `nr, nc`: you step into the cell that made you turn.
- Checking only the walls and not `seen`: the second lap runs over the first.
- `while` with no count, stopping when the cell ahead is blocked: on a single column or a 1x1 grid it stops before
  it starts, or loops forever.
- `(nr, nc) in seen` with `seen` a list: right answer, but every check scans the whole list. Use a set (or mark
  the grid itself).
"""


# --- task ---
def spiral_order(matrix: list[list[int]]) -> list[int]:
    """Return every value of the matrix in spiral order: along the top row to the right, down the right side, back
    along the bottom, up the left, then the same again one ring in. The matrix has at least one row and one column.
    Walk it with a position and a direction that turns when blocked."""
    ROWS, COLS = len(matrix), len(matrix[0])
    dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    seen = set()
    r = c = d = 0
    out = []
    for _ in range(ROWS * COLS):
        out.append(matrix[r][c])
        seen.add((r, c))
        nr, nc = r + dirs[d][0], c + dirs[d][1]
        if not (0 <= nr < ROWS and 0 <= nc < COLS) or (nr, nc) in seen:
            d = (d + 1) % 4
            nr, nc = r + dirs[d][0], c + dirs[d][1]
        r, c = nr, nc
    return out


if __name__ == "__main__":
    assert spiral_order([[7]]) == [7]
    assert spiral_order([[1, 2, 3]]) == [1, 2, 3]  # one row
    assert spiral_order([[1], [2], [3]]) == [1, 2, 3]  # one column: the first move is a turn
    assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]
    assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert spiral_order([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
    assert spiral_order([[1, 2], [3, 4], [5, 6], [7, 8]]) == [1, 2, 4, 6, 8, 7, 5, 3]  # tall
    assert spiral_order([[i * 5 + j for j in range(5)] for i in range(5)]) == [
        0, 1, 2, 3, 4, 9, 14, 19, 24, 23, 22, 21, 20, 15, 10, 5, 6, 7, 8, 13, 18, 17, 16, 11, 12]
    assert spiral_order([[0, 0], [0, 0]]) == [0, 0, 0, 0]  # repeated values: the walk can't rely on them

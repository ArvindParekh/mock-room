"""Move a robot by commands

id: grid-walk--robot
variant of: grid-walk
order: 463
patterns: matrix
needs: grid-walk
minutes: 6
problem: walking-robot-simulation

shape: The same state as the spiral, driven by commands instead of a rule: a position `r, c` and a heading `d`
into four direction vectors. "L" and "R" change only `d`. "F" looks at the cell ahead and moves only if it's on the
plan and not a wall. Nothing else changes, so there's nothing else to track.

key lines:
- `dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]`: right, down, left, up, each a quarter turn clockwise from the last.
- `d = (d + 1) % 4` for "R" and `d = (d - 1) % 4` for "L": Python's `%` keeps `-1 % 4` at 3, so left from right is
  up.
- `nr, nc = r + dirs[d][0], c + dirs[d][1]`, then the bounds check, then `grid[nr][nc] != "#"`, in that order: the
  wall check reads the grid, so it goes after the bounds.

mistakes:
- "L" and "R" swapped: every turn goes the wrong way, and on a symmetric floor it can still look right. Test a
  floor that isn't.
- Moving first and checking after: the robot ends up inside a wall or off the plan.
- `grid[nr][nc]` before `0 <= nr < ROWS`: at the left or top edge, `-1` reads the far side instead of failing.
"""


# --- task ---
def robot(grid: list[str], commands: str) -> tuple[int, int]:
    """A robot stands on a floor plan: equal-length strings where "." is floor and "#" is a wall. It starts at row 0,
    column 0, facing right. "F" moves it one cell forward unless that cell is a wall or off the plan (then it stays).
    "L" and "R" turn it 90 degrees left or right without moving. Return where it ends up, as (row, column)."""
    dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    r = c = d = 0
    for ch in commands:
        if ch == "R":
            d = (d + 1) % 4
        elif ch == "L":
            d = (d - 1) % 4
        else:
            nr, nc = r + dirs[d][0], c + dirs[d][1]
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] != "#":
                r, c = nr, nc
    return (r, c)


if __name__ == "__main__":
    assert robot(["...", ".#.", "..."], "FFRFF") == (2, 2)
    assert robot(["..."], "") == (0, 0)
    assert robot(["..."], "FFFFF") == (0, 2)  # stops at the edge
    assert robot(["..", "#."], "RF") == (0, 0)  # a wall right below
    assert robot(["...", "...", "..."], "LF") == (0, 0)  # facing up at the top edge
    assert robot(["...", "...", "..."], "RRRRF") == (0, 1)  # four turns face right again
    assert robot(["...", "...", "..."], "RFLF") == (1, 1)
    assert robot([".#..", "....", "...."], "RFFLFFLF") == (1, 2)
    assert robot(["."], "FLFRF") == (0, 0)
    assert robot(["....", "....", "...."], "FFLLF") == (0, 1)  # two lefts turn it around
    assert robot(["...", "...", "..#"], "FFRFFLF") == (1, 2)  # the wall on the way down stops it a cell early

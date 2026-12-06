"""Draw a spiral in #

id: grid-walk--draw
variant of: grid-walk
order: 462
patterns: matrix
needs: grid-walk
minutes: 8
problem: spiral-matrix

shape: A common easy practical question. Don't print while you work it out: work out the picture first, then print it.
Make an n by n grid of spaces in memory and walk a pen on it, drawing `#` as it goes. Start at the top right heading
left, and turn counter-clockwise (left, down, right, up). The gap between rings comes from looking two cells
ahead: step forward only if the next cell is on the grid and blank, and the cell after it isn't already `#`. When
the pen can't step, it turns. When it can't step even after turning, it's done. Then join the rows.

key lines:
- `grid = [[" "] * n for _ in range(n)]`: the canvas. The picture is built here, and printed once at the end.
- `dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]`: left, down, right, up. Each is a quarter turn counter-clockwise
  from the one before.
- `ok(r + dr, c + dc) and not drawn(r + 2 * dr, c + 2 * dc)`: the next cell is free, and the one after it isn't
  drawn. The second half is what leaves one blank between rings.
- `turns` counts turns in a row with no step between them. A step resets it to 0; two turns in a row means the pen
  is boxed in.
- `"\n".join("".join(row) for row in grid)`: the rows, with no trailing newline.

mistakes:
- Looking only one cell ahead: the rings touch, and the inside fills in solid.
- Stopping after the first failed turn: on some sizes the pen still has one more side to draw.
- `drawn(r, c)` reading `grid[r][c]` before checking bounds: a cell two steps ahead is often off the grid.
- Printing row by row from a formula on `r` and `c`: every ring needs its own case, and that's where the round got
  stuck. Build the grid, then print.
"""


# --- task ---
def draw_spiral(n: int) -> str:
    """Return an n by n spiral of "#" as one string: n rows of n characters, blanks as spaces, rows joined by "\\n"
    with no trailing newline. The pen starts at the top right, draws left along the top, then down, right, up, and
    keeps going inward, always leaving one blank between rings. n >= 1. For n = 6:
        ######
        #
        # ####
        # ## #
        #    #
        ######
    (every row is padded with spaces to n characters)."""
    grid = [[" "] * n for _ in range(n)]
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]

    def ok(r, c):
        return 0 <= r < n and 0 <= c < n and grid[r][c] == " "

    def drawn(r, c):
        return 0 <= r < n and 0 <= c < n and grid[r][c] == "#"

    r, c, d, turns = 0, n - 1, 0, 0
    grid[r][c] = "#"
    while turns < 2:
        dr, dc = dirs[d]
        if ok(r + dr, c + dc) and not drawn(r + 2 * dr, c + 2 * dc):
            r, c = r + dr, c + dc
            grid[r][c] = "#"
            turns = 0
        else:
            d = (d + 1) % 4
            turns += 1
    return "\n".join("".join(row) for row in grid)


if __name__ == "__main__":
    assert draw_spiral(1) == "#"
    assert draw_spiral(2) == "##\n##"
    assert draw_spiral(3) == "###\n#  \n###"
    assert draw_spiral(4) == "####\n#   \n# ##\n####"
    assert draw_spiral(6) == "######\n#     \n# ####\n# ## #\n#    #\n######"
    assert draw_spiral(8) == ("########\n#       \n# ######\n# #    #\n# # ## #\n# #### #\n#      #\n########")
    big = draw_spiral(30).split("\n")
    assert len(big) == 30 and all(len(row) == 30 for row in big)  # padded to n, no trailing newline
    assert big[0] == "#" * 30 and big[-1] == "#" * 30 and big[1] == "#" + " " * 29
    assert draw_spiral(10).split("\n")[5] == "# # ## # #"

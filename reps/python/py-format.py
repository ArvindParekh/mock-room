r"""Right-align cells with str and rjust

id: py-format
order: 480
minutes: 2
why here: Printing a pattern or a table is a common easy practical question. Have rjust, ljust and f-string padding
ready.
signals: rjust|ljust|\.center\(|f-string|format spec|:>\d|:<\d|align

shape: Turn each cell into a string, pad it on the left to the width with `rjust`, and join the padded cells with
the separator.

key lines:
- `str(c).rjust(width)` pads with spaces on the left, so the text ends at the right edge. `ljust` pads on the right.
- `f"{c:>{width}}"` does the same in an f-string and works on numbers directly: `>` right, `<` left, `^` center.

mistakes:
- `c.rjust(width)` on a number raises an AttributeError: only strings have rjust. Convert with `str(c)` first.
- `ljust` left-aligns: it gives "a   " where you want "  a". The r in rjust is the side the text sits on.
"""


# --- task ---
def format_row(cells: list, width: int) -> str:
    """Turn each cell into a string, right-align it to width characters by padding with spaces on the left, and join
    the cells with " | ". No cell is longer than width. Example: format_row(["a", 12], 3) == "  a |  12"."""
    return " | ".join([str(c).rjust(width) for c in cells])


if __name__ == "__main__":
    assert format_row(["a", 12], 3) == "  a |  12"
    assert format_row([], 4) == ""
    assert format_row(["x"], 1) == "x"  # already full width
    assert format_row([1, 22, 333], 3) == "  1 |  22 | 333"
    assert format_row(["ab", "c"], 4) == "  ab |    c"
    assert format_row([0, -5], 2) == " 0 | -5"  # 0 and negatives are numbers too

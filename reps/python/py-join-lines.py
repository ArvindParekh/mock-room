r"""Build CSV text with two joins

id: py-join-lines
order: 500
minutes: 1.5
why here: Building output line by line with join is faster and cleaner than `+=` in a loop, which matters in
formatting-heavy practical rounds.
signals: \\n['\"]\.join|csv|join\(lines\)|newline

shape: Join each row's cells with commas to get one line, collect the lines in a list, then join the lines with
"\n". join puts the separator only between items, so there's no trailing newline to strip.

key lines:
- `lines.append(",".join(row))` makes one line per row.
- `"\n".join(lines)` puts a newline between lines and none after the last.

mistakes:
- Adding `line + "\n"` for every row leaves a newline at the end: "a,b\nc,d\n" instead of "a,b\nc,d".
- `",".join(rows)` on the list of rows raises a TypeError: join takes strings, and each row is a list. Join each
  row first.
"""


# --- task ---
def to_csv(rows: list[list[str]]) -> str:
    r"""Join each row's strings with commas, and join those lines with a newline between them and none at the end.
    Example: to_csv([["a", "b"], ["c", "d"]]) == "a,b\nc,d"."""
    lines = []
    for row in rows:
        lines.append(",".join(row))
    return "\n".join(lines)


if __name__ == "__main__":
    assert to_csv([["a", "b"], ["c", "d"]]) == "a,b\nc,d"
    assert to_csv([]) == ""
    assert to_csv([["solo"]]) == "solo"
    assert to_csv([["id", "name"], ["1", "Ann"], ["2", ""]]) == "id,name\n1,Ann\n2,"  # an empty cell keeps its comma
    assert to_csv([["x"], ["y"]]) == "x\ny"  # no newline at the end

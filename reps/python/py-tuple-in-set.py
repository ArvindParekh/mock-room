r"""Cells as tuples in a set

id: py-tuple-in-set
order: 70
minutes: 1
why here: `visit.add(row, col)` raises a TypeError in grid problems: add takes one item, so store the pair as a tuple.
signals: add takes (exactly )?one|\.add\(\(|store (the )?pairs? as a tuple|set\.add

shape: A grid cell goes into a set as one tuple, `(r, c)`, so `.add` gets one item and `(r, c) in visit` can find
it later.

key lines:
- `for r, c in pairs:` unpacks each two-item pair into two names.
- `visit.add((r, c))`: the inner parentheses build the tuple, the outer ones are the call.

mistakes:
- `visit.add(r, c)` raises `TypeError: set.add() takes exactly one argument`. Add the tuple: `visit.add((r, c))`.
- `visit.add([r, c])` raises a TypeError (unhashable type: 'list'): sets hold only values that can't change, so use a
  tuple, not a list.
"""


# --- task ---
def to_cells(pairs: list[list[int]]) -> set[tuple[int, int]]:
    """Turn [row, col] pairs into a set of (row, col) tuples, adding them one at a time with .add.
    [[0, 1], [2, 3]] -> {(0, 1), (2, 3)}."""
    visit = set()
    for r, c in pairs:
        visit.add((r, c))
    return visit


if __name__ == "__main__":
    assert to_cells([[0, 1], [2, 3]]) == {(0, 1), (2, 3)}
    assert to_cells([]) == set()
    assert type(to_cells([])) is set
    assert to_cells([[1, 1], [1, 1]]) == {(1, 1)}  # duplicates collapse
    assert to_cells([[0, 1], [1, 0]]) == {(0, 1), (1, 0)}  # (row, col) order matters
    assert (2, 3) in to_cells([[2, 3]])
    assert to_cells([[-1, 0]]) == {(-1, 0)}

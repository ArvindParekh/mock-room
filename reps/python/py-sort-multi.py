r"""Sort by two keys, two directions

id: py-sort-multi
order: 190
minutes: 1.5
why here: Negating a number in the key sorts it the other way, so one key handles both directions.
signals: key=lambda \w+: \(|two keys|ties? by

shape: A tuple key sorts by its first item, then by the next on ties; putting a minus on the score makes high scores
come first while names still go A to Z.

key lines:
- `sorted(players, key=lambda p: (-p[1], p[0]))`: `-p[1]` puts high scores first, and `p[0]` breaks ties by name,
  smallest (A) first.

mistakes:
- `key=lambda p: (p[1], p[0])` with `reverse=True` reverses the names too, so equal scores come out Z to A. Negate
  only the score.
- `key=lambda p: (p[0], -p[1])` sorts by name first: the tuple's order is the order of priority, so the score goes
  first.
"""


# --- task ---
def rank(players: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """Return the (name, score) pairs sorted by score, highest first, with equal scores by name A to Z, using one
    sorted() call. [("bo", 5), ("al", 9), ("cy", 5)] -> [("al", 9), ("bo", 5), ("cy", 5)]."""
    return sorted(players, key=lambda p: (-p[1], p[0]))


if __name__ == "__main__":
    assert rank([("bo", 5), ("al", 9), ("cy", 5)]) == [("al", 9), ("bo", 5), ("cy", 5)]
    assert rank([]) == []
    assert rank([("x", 1)]) == [("x", 1)]
    assert rank([("cy", 5), ("bo", 5), ("al", 5)]) == [("al", 5), ("bo", 5), ("cy", 5)]  # all tied: A to Z
    assert rank([("al", 1), ("bo", 2)]) == [("bo", 2), ("al", 1)]  # score beats name
    assert rank([("zed", 0), ("amy", -3), ("bob", 0)]) == [("bob", 0), ("zed", 0), ("amy", -3)]

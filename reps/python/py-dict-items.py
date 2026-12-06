r"""Loop over keys and values with .items()

id: py-dict-items
order: 440
minutes: 1
why here: `.items()` gives key and value together; looping over a dict alone gives only keys.
signals: \.items\(\)|keys and values

shape: `for k, v in d.items():` hands you each key with its value, and `res[v] = k` stores them the other way round.

key lines:
- `d.items()` yields (key, value) pairs, and `k, v` unpacks each pair into two names.

mistakes:
- `for k, v in d:` loops over the keys only and tries to split each key into two names: a TypeError for int keys, a
  ValueError for most string keys, and a two-letter key like "ab" quietly becomes k = "a", v = "b".
- `for k, v in d.items:` without parentheses loops over the method itself and raises a TypeError ("not iterable").
  Call it: `d.items()`.
"""


# --- task ---
def invert(d: dict) -> dict:
    """A new dict in which each value of d is a key and its key is the value. The values of d are all different.
    Example: invert({"a": 1, "b": 2}) == {1: "a", 2: "b"}."""
    res = {}
    for k, v in d.items():
        res[v] = k
    return res


if __name__ == "__main__":
    assert invert({"a": 1, "b": 2}) == {1: "a", 2: "b"}
    assert invert({}) == {}
    assert invert({"x": "y"}) == {"y": "x"}
    assert invert({1: 10, 2: 20, 3: 30}) == {10: 1, 20: 2, 30: 3}
    assert invert({"ab": 5}) == {5: "ab"}  # a two-letter key stays whole

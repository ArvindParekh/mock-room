r"""Read a record with dict.get and a default

id: py-dict-get
order: 490
minutes: 1.5
why here: Turning record dicts into rows is a common practical question, and a missing key is the classic edge case.
signals: \.get\(\w+, ?['\"]|missing key|KeyError

shape: `record.get(k, "")` returns the value when k is there and "" when it isn't. Walk the keys in their order and
turn each value into a string.

key lines:
- `record.get(k, "")`: the second argument is what comes back for a missing key, instead of a KeyError.
- `str(...)` around it, so numbers and True come out as "30" and "True".

mistakes:
- `record[k]` raises a KeyError on the first missing key. Use `.get(k, "")`.
- `record.get(k)` with no default returns None, and `str(None)` is the text "None", which ends up in the row.
- `record.get(k) or ""` also turns a real 0 into "", because 0 is falsy. Pass the default to get instead.
"""


# --- task ---
def to_row(record: dict, keys: list[str]) -> list[str]:
    """record's values for keys, in the order of keys, each turned into a string. A key missing from record gives "".
    Example: to_row({"name": "Ann", "age": 30}, ["name", "city", "age"]) == ["Ann", "", "30"]."""
    return [str(record.get(k, "")) for k in keys]


if __name__ == "__main__":
    assert to_row({"name": "Ann", "age": 30}, ["name", "city", "age"]) == ["Ann", "", "30"]
    assert to_row({}, ["id"]) == [""]
    assert to_row({"id": 1}, []) == []
    assert to_row({"a": "x", "b": "y"}, ["b", "a"]) == ["y", "x"]  # the order of keys, not of record
    assert to_row({"balance": 0}, ["balance"]) == ["0"]  # 0 is a value, not a missing key
    assert to_row({"id": 7, "vip": True}, ["id", "vip"]) == ["7", "True"]

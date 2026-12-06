r"""Append to an outer list from a nested function

id: py-closure-list
order: 360
minutes: 1.5
why here: Mutating an outer list needs no `nonlocal`; reassigning the name does. That's the rule behind every
`res = []` with a nested dfs.
signals: nested function.*(append|list)|outer list

shape: `res.append(x)` changes the list that the outer `res` already names, so the nested function can use it
with no declaration. Only assigning to the name itself needs `nonlocal`.

key lines:
- `res = []` once, in the outer function, before the nested def.
- `res.append(x)` inside the nested function changes that one list in place.

mistakes:
- `res += [x]` (or `res = res + [x]`) inside the nested function is an assignment, so it makes res local there and
  raises an UnboundLocalError. Use `res.append(x)`.
- `res = []` inside the nested function makes a new empty list on every call, and the outer res stays empty.
"""


# --- task ---
def collect_evens(nums: list[int]) -> list[int]:
    """The even numbers of nums, in order, collected by a nested function that appends to a list res defined in
    collect_evens. Example: collect_evens([1, 2, 3, 4]) == [2, 4]."""
    res = []

    def visit(x):
        if x % 2 == 0:
            res.append(x)

    for x in nums:
        visit(x)
    return res


if __name__ == "__main__":
    assert collect_evens([1, 2, 3, 4]) == [2, 4]
    assert collect_evens([]) == []
    assert collect_evens([1, 3, 5]) == []
    assert collect_evens([0, -2, 7]) == [0, -2]  # 0 and negatives can be even
    assert collect_evens([8, 8, 1]) == [8, 8]

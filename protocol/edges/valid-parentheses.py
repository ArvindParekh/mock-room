r"""Balanced brackets

id: valid-parentheses
order: 80
minutes: 3
problem: valid-parentheses
kinds: empty, single-char, unsorted, nested
example: is_valid("()[]{}") == True

prompt:
You get a string made only of the characters ( ) [ ] { }. It's valid if every opening bracket is closed by
a bracket of the same type, and brackets close in the right order: the most recently opened one closes
first. Return whether s is valid.

    is_valid("()[]{}")  -> True
"""


# --- reference ---
def is_valid(s: str) -> bool:
    match = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in match:
            if not stack or stack.pop() != match[c]:
                return False
        else:
            stack.append(c)
    return not stack


# --- mutants ---
def rejects_closer_first(s):
    """empty: it rejects a string that starts with a closer by reading s[0] up front, so "" raises IndexError."""
    if s[0] in ")]}":
        return False
    match = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in match:
            if not stack or stack.pop() != match[c]:
                return False
        else:
            stack.append(c)
    return not stack


def forgets_leftovers(s):
    """single-char: it never checks that the stack is empty at the end, so "(" (opened, never closed) is valid
    to it."""
    match = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in match:
            if not stack or stack.pop() != match[c]:
                return False
        else:
            stack.append(c)
    return True


def pops_blind(s):
    """unsorted: it pops without checking the stack has anything, so a closer before any opener, like ")(", raises
    IndexError."""
    match = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in match:
            if stack.pop() != match[c]:
                return False
        else:
            stack.append(c)
    return not stack


def counts_each_type(s):
    """unsorted: it only counts opens and closes of each type, so order never matters: ")(" and "([)]" balance out
    and count as valid."""
    match = {")": "(", "]": "[", "}": "{"}
    balance = {"(": 0, "[": 0, "{": 0}
    for c in s:
        if c in match:
            balance[match[c]] -= 1
        else:
            balance[c] += 1
    return all(v == 0 for v in balance.values())


def pairs_side_by_side(s):
    """nested: it checks s in neighboring pairs, s[0] with s[1], s[2] with s[3]..., so a pair inside another, like
    "([])", fails."""
    match = {")": "(", "]": "[", "}": "{"}
    if len(s) % 2:
        return False
    for i in range(0, len(s), 2):
        if match.get(s[i + 1]) != s[i]:
            return False
    return True


if __name__ == "__main__":
    assert is_valid("") == True  # empty
    assert is_valid("(") == False  # single-char
    assert is_valid(")") == False  # single-char
    assert is_valid(")(") == False  # unsorted
    assert is_valid("([)]") == False  # unsorted
    assert is_valid("([]{})") == True  # nested
    assert is_valid("{[()]}") == True  # nested

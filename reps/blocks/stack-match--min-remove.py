"""Repair brackets with a stack of indices

id: stack-match--min-remove
variant of: stack-match
order: 70
patterns: stack
needs:
minutes: 5
problem: minimum-remove-to-make-valid-parentheses

shape: Same stack of brackets still open, but instead of answering yes or no you repair the string. A ")" with
nothing to close is removed on the spot, and every "(" still on the stack at the end is removed too. The stack
holds positions, so at the end you know exactly which "(" to remove.

key lines:
- `stack.append(i)` pushes the position, not the character: there's only one kind of bracket, and what you need at
  the end is where each leftover "(" sits.
- `chars[i] = ""` blanks a character in the list of the string's characters, and `"".join(chars)` leaves it out.
- `for i in stack: chars[i] = ""` after the loop removes the openers that were never closed.

mistakes:
- Ending like the base, which only checked `not stack`, leaves the unclosed openers in: "))((" gives "((" instead
  of "". Every index left on the stack must be removed.
- Removing leftover "(" from the front of the string, as a simple open count would, removes the wrong ones: in
  "()(" the open one is the last, and removing the first leaves ")(".
- Popping without checking the stack first: on ")" the stack is empty and `stack.pop()` raises an IndexError.
"""


# --- task ---
def min_remove_to_make_valid(s: str) -> str:
    """s holds lowercase letters and the brackets "(" and ")". Remove as few brackets as possible so that every ")"
    closes an earlier "(" and no "(" is left open, and return the result; letters all stay. If several results are
    possible, return any one. Example: "a)b(c)d" -> "ab(c)d", "))((" -> ""."""
    chars = list(s)
    stack = []  # indices of the "(" not closed yet
    for i, c in enumerate(chars):
        if c == "(":
            stack.append(i)
        elif c == ")":
            if stack:
                stack.pop()
            else:
                chars[i] = ""  # nothing open to close
    for i in stack:
        chars[i] = ""  # never closed
    return "".join(chars)


if __name__ == "__main__":
    assert min_remove_to_make_valid("lee(t(c)o)de)") in ("lee(t(c)o)de", "lee(t(co)de)", "lee(t(c)ode)")
    assert min_remove_to_make_valid("a)b(c)d") == "ab(c)d"
    assert min_remove_to_make_valid("))((") == ""  # the leftover openers go too
    assert min_remove_to_make_valid("") == ""
    assert min_remove_to_make_valid("abc") == "abc"
    assert min_remove_to_make_valid("()(") == "()"  # remove the "(" that's open, not the first one
    assert min_remove_to_make_valid("(a(b)") in ("a(b)", "(ab)")
    assert min_remove_to_make_valid(")(") == ""
    assert min_remove_to_make_valid("(()))(") == "(())"

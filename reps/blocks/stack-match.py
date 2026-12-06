"""Match brackets with a stack

id: stack-match
order: 70
patterns: stack
needs:
minutes: 3
problem: valid-parentheses

shape: Push every opening bracket. A closing bracket must match the most recent unclosed opener, which sits on top
of the stack. If it matches, pop it; if it doesn't, or the stack is empty, the string is invalid. At the end
nothing may be left open.

key lines:
- `closeToOpen = {")": "(", "]": "[", "}": "{"}` tells you which opener each closer needs, and `c in closeToOpen`
  asks "is this a closer?".
- `if stack and stack[-1] == closeToOpen[c]:` checks the stack isn't empty before peeking at the top with
  `stack[-1]`.
- `return not stack` at the end: an empty list is falsy, so `not stack` means "everything was closed".

mistakes:
- `c == "(" | "{"` is a TypeError: `|` is bitwise or, not "either of these". Test membership instead:
  `c in "({["`.
- Peeking or popping without checking the stack first: on input `"]"` the stack is empty, so `stack[-1]` or
  `stack.pop()` raises an IndexError. Check `stack` (or `not stack` for "is it empty") before you touch the top.
- Ending with `return True`: `"(("` never hits a mismatch but leaves two brackets open, so it must be False. Return
  `not stack`.
- Popping on any closer without comparing kinds lets `"(]"` through. The top must be this closer's own opener.
"""


# --- task ---
def is_valid(s: str) -> bool:
    """s contains only the characters ()[]{}. Return True if every bracket is closed by one of the same kind, and the
    most recently opened bracket is always closed first. The empty string is valid.
    Example: "([]{})" -> True, "(]" -> False, "([)]" -> False."""
    stack = []
    closeToOpen = {")": "(", "]": "[", "}": "{"}

    for c in s:
        if c in closeToOpen:
            if stack and stack[-1] == closeToOpen[c]:
                stack.pop()
            else:
                return False
        else:
            stack.append(c)
    return not stack


if __name__ == "__main__":
    assert is_valid("()") is True
    assert is_valid("()[]{}") is True
    assert is_valid("{[]}") is True
    assert is_valid("") is True
    assert is_valid("(]") is False  # the wrong kind
    assert is_valid("([)]") is False  # the wrong order
    assert is_valid("((") is False  # left open
    assert is_valid("]") is False  # a closer with nothing to close
    assert is_valid("){") is False
    assert is_valid("([]{[]})()") is True

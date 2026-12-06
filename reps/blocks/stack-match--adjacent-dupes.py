"""Cancel equal neighbors with a stack

id: stack-match--adjacent-dupes
variant of: stack-match
order: 70
patterns: stack
needs:
minutes: 3
problem: remove-all-adjacent-duplicates-in-string

shape: Same stack, with a different matching rule: a letter cancels the letter right before it when they're equal,
and the answer is whatever is left on the stack, not True or False. Removing a pair can bring two equal letters
together, and the stack handles that for free: after a pop, the new top is the letter before the removed pair.

key lines:
- `if stack and stack[-1] == c: stack.pop()`: an equal top cancels with this letter, and neither is kept.
- `else: stack.append(c)` keeps the letter, and it may cancel with a later one.
- `return "".join(stack)`: the stack, read bottom to top, is the string that's left.

mistakes:
- Comparing each letter with its neighbor in s, not with the top of the stack, misses pairs that only meet after a
  removal: "abba" must give "", but one pass that removes "bb" leaves "aa".
- Ending with the base's `return not stack` returns a bool. The answer here is the stack itself, joined.
- Popping on a match and then pushing the letter anyway keeps one of the pair: "aa" gives "a" instead of "".
"""


# --- task ---
def remove_duplicates(s: str) -> str:
    """Repeatedly remove two equal letters that sit next to each other, until no such pair is left, and return what
    remains. s is non-empty, lowercase a-z. Example: "abbaca" -> "ca" (remove "bb", which brings "aa" together, then
    remove "aa")."""
    stack = []
    for c in s:
        if stack and stack[-1] == c:
            stack.pop()
        else:
            stack.append(c)
    return "".join(stack)


if __name__ == "__main__":
    assert remove_duplicates("abbaca") == "ca"
    assert remove_duplicates("azxxzy") == "ay"
    assert remove_duplicates("a") == "a"
    assert remove_duplicates("aa") == ""
    assert remove_duplicates("abba") == ""  # removing "bb" brings the two a's together
    assert remove_duplicates("aaa") == "a"  # pairs cancel, not whole runs
    assert remove_duplicates("abc") == "abc"
    assert remove_duplicates("aabbccd") == "d"

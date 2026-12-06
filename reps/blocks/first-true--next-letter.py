"""First letter after target, wrapping round

id: first-true--next-letter
variant of: first-true
order: 100
patterns: binary-search
needs: binary-search
minutes: 3
problem: find-smallest-letter-greater-than-target

shape: Same first-true search, with a stricter question: "is letters[i] > target?". Equal letters are false, so the
search moves past every copy of target. If no letter is bigger, l ends at len(letters) and the answer wraps round to
the first letter.

key lines:
- `if letters[m] > target: r = m`: strictly bigger is true. Equal goes to `l = m + 1`, with the smaller ones.
- `if l == len(letters): return letters[0]`: nothing comes after target, so wrap round.
- `return letters[l]`, the letter itself, not its index.

mistakes:
- Pasting the base's `>=` returns target itself when it's in the list: `["c", "f", "j"]` with "c" gives "c" instead
  of "f".
- Leaving out the wrap: when every letter is at most target, l is len(letters) and `letters[l]` raises an
  IndexError.
- Returning `l`, the insert position, as search-insert does. The answer here is a letter.
"""


# --- task ---
def next_greatest_letter(letters: list[str], target: str) -> str:
    """letters is sorted ascending, may repeat, and holds at least two different letters. Return the first letter in
    it that comes strictly after target in the alphabet; if there is none, wrap round and return letters[0]. Run in
    O(log n). Example: ["c", "f", "j"], target "c" -> "f"; target "k" -> "c"."""
    l, r = 0, len(letters)
    while l < r:
        m = (l + r) // 2
        if letters[m] > target:
            r = m
        else:
            l = m + 1
    if l == len(letters):
        return letters[0]
    return letters[l]


if __name__ == "__main__":
    assert next_greatest_letter(["c", "f", "j"], "a") == "c"
    assert next_greatest_letter(["c", "f", "j"], "c") == "f"  # strictly after: not "c" itself
    assert next_greatest_letter(["c", "f", "j"], "d") == "f"
    assert next_greatest_letter(["c", "f", "j"], "j") == "c"  # nothing after: wrap round
    assert next_greatest_letter(["c", "f", "j"], "k") == "c"
    assert next_greatest_letter(["e", "e", "e", "n"], "e") == "n"  # past every copy
    assert next_greatest_letter(["x", "x", "y", "y"], "z") == "x"
    assert next_greatest_letter(["a", "b"], "a") == "b"

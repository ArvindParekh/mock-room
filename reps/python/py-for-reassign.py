r"""Skip ahead with a while loop, not i += 1 in a for

id: py-for-reassign
order: 520
minutes: 1.5
why here: `r += 1` inside `for r in ...`, left over from a while loop, does nothing: the loop sets `r` again on every
pass.
signals: for \w+ in range.*\+= ?1|loop variable.*(chang|reassign|increment|skip|ignor)|(increment|chang|modify)\w* (the )?(loop|for)[ -]?(variable|index|counter)|\+= ?1 (inside|in) (a |the )?for|skip(ping)? (over )?(the )?next (item|element|index|one)

shape: A for loop sets its variable again from the range on every pass, so `i += 1` inside it is thrown away. When
you need to jump ahead by more than one, own the index yourself with a while loop.

key lines:
- `while i < len(tokens):` you control i, so nothing resets it.
- `i += 2` on "skip" steps past the marker and the token after it. Every other path does `i += 1`.

mistakes:
- `for i in range(len(tokens))` with `i += 1` on "skip": the next pass sets i back to the next index, so the token after the marker is kept anyway. Use a while loop.
- `i += 1` on "skip" in the while loop only drops the marker, not the token after it. Step by 2.
"""


# --- task ---
def drop_skipped(tokens: list[str]) -> list[str]:
    """Return the tokens in order, except that each "skip" is dropped along with the one token right after it
    (even if that token is also "skip"). tokens may be empty; a "skip" at the very end just drops itself.
    Example: drop_skipped(["a", "skip", "b", "c"]) == ["a", "c"]."""
    out = []
    i = 0
    while i < len(tokens):
        if tokens[i] == "skip":
            i += 2
        else:
            out.append(tokens[i])
            i += 1
    return out


if __name__ == "__main__":
    assert drop_skipped(["a", "skip", "b", "c"]) == ["a", "c"]
    assert drop_skipped([]) == []
    assert drop_skipped(["a", "b"]) == ["a", "b"]
    assert drop_skipped(["skip", "x"]) == []
    assert drop_skipped(["a", "skip"]) == ["a"]
    assert drop_skipped(["skip", "skip", "a"]) == ["a"]  # the second skip is the dropped token
    assert drop_skipped(["skip", "a", "skip", "b", "c"]) == ["c"]

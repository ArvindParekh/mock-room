r"""Classify a bracket with in, elif and else

id: py-logic
order: 310
minutes: 1.5
why here: `ch == '(' | "{"` raises a TypeError, and `&` for `and` misfires around comparisons. Python spells logic as
words.
signals: bitwise (or|and)|logical (and|or)|right way to write and|how to do and|`\|` is

shape: `ch in "([{"` asks whether ch is one of those characters. Chain the cases with `if`, `elif` and `else`.

key lines:
- `if ch in "([{":` replaces `ch == "(" or ch == "[" or ch == "{"`.
- Logic is spelled `and`, `or`, `not`. `&` and `|` are bitwise operators for numbers and sets, and they bind tighter
  than `==`, so `r >= 0 & c >= 0` doesn't mean what it looks like.

mistakes:
- `ch == "(" | "{"` raises a TypeError: `|` runs before `==`, and `"(" | "{"` isn't defined for strings.
  Write `ch in "({"`.
- `ch == "(" or "{"` is always true: it reads as `(ch == "(") or "{"`, and a non-empty string counts as true, so
  every character comes out "open". Compare ch each time, or use `in`.
"""


# --- task ---
def kind(ch: str) -> str:
    """Classify the single character ch: "open" for ( [ {, "close" for ) ] }, and "other" for anything else.
    Example: kind("[") == "open"."""
    if ch in "([{":
        return "open"
    elif ch in ")]}":
        return "close"
    else:
        return "other"


if __name__ == "__main__":
    assert kind("(") == "open"
    assert kind("}") == "close"
    assert kind("[") == "open"
    assert kind("]") == "close"
    assert kind("a") == "other"
    assert kind(" ") == "other"

r"""Line up a receipt with f-string widths

id: py-fstring-width
order: 510
needs: py-format
minutes: 2
why here: Padding by hand with `" " * (width - len(str(amount)) + 1)` is one space off on every line, and cents
without `:02d` read 5 as "50". The format spec does both right.
signals: [Ff]ormat spec(ifier)?|:[<>^]?\{\w+\}|\{\w+ ?% ?100(:02d)?\}|Invalid format specifier|" " \* \(\w+ - len\(|cents? (as|to) dollars|extra space

shape: First turn each amount into its final text, `f"{c // 100}.{c % 100:02d}"`, then measure the widths from those
strings and let the format spec do the padding: `{desc:<{dw}}` and `{amt:>{w}}`.

key lines:
- `f"{c // 100}.{c % 100:02d}"`: `:02d` zero-pads the cents, so 5 cents prints as "0.05", not "0.5".
- `w = max(len(s) for s in amounts)` measures the text that gets printed, not the raw int.
- `f"{d:<{dw}}  {a:>{w}}"`: a width inside braces can be a variable. `<` pads on the right, `>` pads on the left.

mistakes:
- `{c % 100}` without `:02d` prints 5 cents as "0.5". Zero-pad the cents with `:02d`.
- Padding by hand with `" " * (w - len(a) + 1) + a` adds one space too many on every line. Use `{a:>{w}}` and let it count.
- `{a:{w}}` with no `>` left-aligns, because strings default to left alignment (only numbers default to right). Write `>`.
"""


# --- task ---
def receipt(items: list[tuple[str, int]]) -> list[str]:
    """Return one line per (description, cents) item: the description left-aligned to the longest description's
    width, two spaces, then the amount as dollars.cents (always two cent digits) right-aligned to the longest
    amount's width. items is non-empty, cents >= 0, and descriptions have no spaces.
    Example: receipt([("tea", 5), ("cake", 1250)]) == ["tea    0.05", "cake  12.50"]."""
    amounts = [f"{c // 100}.{c % 100:02d}" for _, c in items]
    dw = max(len(d) for d, _ in items)
    w = max(len(s) for s in amounts)
    return [f"{d:<{dw}}  {a:>{w}}" for (d, _), a in zip(items, amounts)]


if __name__ == "__main__":
    assert receipt([("tea", 5), ("cake", 1250)]) == ["tea    0.05", "cake  12.50"]
    assert receipt([("gum", 7)]) == ["gum  0.07"]  # 7 cents is .07, not .7
    assert receipt([("x", 0)]) == ["x  0.00"]
    assert receipt([("a", 100), ("bread", 99)]) == ["a      1.00", "bread  0.99"]
    assert receipt([("rent", 120000), ("fee", 250)]) == ["rent  1200.00", "fee      2.50"]
    lines = receipt([("coffee", 350), ("tip", 45), ("sandwich", 1099)])
    assert lines[1] == "tip        0.45"
    assert len(set(len(line) for line in lines)) == 1  # every line the same width

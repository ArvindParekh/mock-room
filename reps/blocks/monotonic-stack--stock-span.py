"""Stock span, one price at a time

id: monotonic-stack--stock-span
variant of: monotonic-stack
order: 80
patterns: monotonic-stack
needs: stack-match
minutes: 5
problem: online-stock-span

shape: Same stack of earlier days, but it looks backward and answers online, one call per day. Each new price pops
every earlier price that is at most it, and its span is 1 plus the spans of the days it popped. A popped day's span
already counts the days that day had popped, so nothing is lost when it leaves the stack.

key lines:
- `span += self.stack.pop()[1]`: a popped day brings its whole span along, so no day is walked over twice.
- `while self.stack and self.stack[-1][0] <= price:` pops on `<=`, because "at most today's" includes equal prices.
  Daily-temperatures popped only on strictly warmer.
- `self.stack` lives on the object, because each call to `next` builds on the calls before it.

mistakes:
- Pasting the base's strict comparison, popping only smaller prices, leaves an equal price out of the span: prices
  50, 50 must give spans 1, 2, and the strict version gives 1, 1.
- `span += 1` per popped day forgets the days it had absorbed: for 100, 60, 70, 80 the 80 pops only the 70, whose
  span is 2, so the 80's span is 3, not 2.
- Making the stack a local variable inside `next` starts it empty on every call, so every span comes out 1.
"""


# --- task ---
class StockSpanner:
    """Prices arrive one day at a time. A day's span is the number of days in a row, ending with that day and going
    back, whose price was at most that day's price. Example: prices 100, 80, 60, 70, 60, 75, 85 have spans
    1, 1, 1, 2, 1, 4, 6."""

    def __init__(self):
        """Start with no prices seen."""
        self.stack = []  # pair: [price, span]

    def next(self, price: int) -> int:
        """Record today's price and return today's span."""
        span = 1
        while self.stack and self.stack[-1][0] <= price:
            span += self.stack.pop()[1]
        self.stack.append([price, span])
        return span


if __name__ == "__main__":
    s = StockSpanner()
    assert [s.next(p) for p in [100, 80, 60, 70, 60, 75, 85]] == [1, 1, 1, 2, 1, 4, 6]
    s = StockSpanner()
    assert s.next(10) == 1
    s = StockSpanner()
    assert [s.next(p) for p in [50, 50]] == [1, 2]  # an equal price is in the span
    s = StockSpanner()
    assert [s.next(p) for p in [100, 60, 70, 80]] == [1, 1, 2, 3]  # the 70 brings the 60 along
    s = StockSpanner()
    assert [s.next(p) for p in [1, 2, 3, 4]] == [1, 2, 3, 4]
    s = StockSpanner()
    assert [s.next(p) for p in [5, 4, 3]] == [1, 1, 1]
    s = StockSpanner()
    assert [s.next(p) for p in [28, 14, 28, 35, 46, 53, 66, 80, 87, 88]] == [1, 1, 3, 4, 5, 6, 7, 8, 9, 10]
    s = StockSpanner()
    assert [s.next(p) for p in [7, 2, 1, 2]] == [1, 1, 1, 3]

r"""A small class: fields and methods through self

id: py-class-self
order: 370
minutes: 3
why here: In design-a-structure problems, `self.peek = None` overwrites a `peek` method, and calling a method without
`self.` is a NameError.
signals: self\.\w+ = None|without `?self|through `?self|missing .?self.?|takes \d+ positional argument|overwrote the method|has to be called through `?self

shape: A class keeps its data in fields like `self.items` and its behavior in methods. Every method takes `self`
first, and reaches every field and every other method through it.

key lines:
- `self.items = []` in `__init__` gives each stack its own list, under a name no method uses.
- `if self.empty():` calls another method of the same object. Inside a class, it's always `self.` something.

mistakes:
- `self.top = None` in `__init__` replaces the method top with None for that object, so `s.top()` raises a
  TypeError ("'NoneType' object is not callable"). Give fields names that no method has.
- `if empty():` without `self.` raises a NameError: a method isn't a plain function in scope. Write `self.empty()`.
- `self.items[-1]` or `self.items.pop()` on an empty list raises an IndexError. Check `self.empty()` first.
"""


# --- task ---
class Stack:
    """A stack of values kept in a Python list. Example: after push(1) and push(2), top() == 2, pop() == 2,
    pop() == 1, and then empty() is True."""

    def __init__(self):
        """Start with an empty stack."""
        self.items = []

    def push(self, x: int) -> None:
        """Put x on top of the stack."""
        self.items.append(x)

    def pop(self) -> int | None:
        """Remove and return the top value, or return None if the stack is empty. Use self.empty()."""
        if self.empty():
            return None
        return self.items.pop()

    def top(self) -> int | None:
        """Return the top value without removing it, or None if the stack is empty. Use self.empty()."""
        if self.empty():
            return None
        return self.items[-1]

    def empty(self) -> bool:
        """True if the stack holds no values, else False."""
        return len(self.items) == 0


if __name__ == "__main__":
    s = Stack()
    assert s.empty() is True
    s.push(1)
    s.push(2)
    assert s.top() == 2
    assert s.empty() is False
    assert s.pop() == 2
    assert s.top() == 1  # pop removed the 2
    assert s.pop() == 1
    assert s.pop() is None  # empty: None, not an IndexError
    assert s.top() is None and s.empty() is True

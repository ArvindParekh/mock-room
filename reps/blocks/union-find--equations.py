"""Check equations with union-find, in two passes

id: union-find--equations
variant of: union-find
order: 340
patterns: union-find
needs: graph-build
minutes: 6
problem: satisfiability-of-equality-equations

shape: Same find and union, but the nodes are the 26 letters and the answer needs two passes. First union every
pair joined by "==", so each group holds letters that must be equal. Only then check each "!=": if its two letters
have the same root, they are forced equal, and the equations can't all hold.

key lines:
- `par = list(range(26))`: one node per letter, numbered with `ord(eq[0]) - ord("a")`.
- The letters sit at `eq[0]` and `eq[3]`, and `eq[1]` tells the kind: "=" for "a==b", "!" for "a!=b".
- The first loop only unions the "==" equations; the second only checks the "!=" ones with
  `find(x) == find(y)`.

mistakes:
- Pasting the base's single pass (union as you go, check as you go) checks a "!=" before the equalities that come
  after it: ["a!=c", "a==b", "b==c"] looks fine when "a!=c" is read, but a = b = c. Do every union first, then
  every check.
- Comparing the letters (`eq[0] == eq[3]`) instead of their roots catches only "a!=a". For ["a==b", "b!=a"] the
  letters differ but the roots are the same. Compare `find(x)` and `find(y)`.
- The second letter is `eq[3]`, not `eq[2]`: index 2 is the "=" sign, and `ord("=") - ord("a")` is -36, which
  is out of range for 26 slots.
"""


# --- task ---
def equations_possible(equations: list[str]) -> bool:
    """Each string in equations is 4 characters, "x==y" or "x!=y", where x and y are lowercase letters standing for
    variables. Return True if you can give every variable a whole number so that all the equations hold. Example:
    ["a==b", "b!=a"] gives False."""
    par = list(range(26))
    rank = [1] * 26

    def find(node):
        p = par[node]
        while p != par[p]:
            par[p] = par[par[p]]
            p = par[p]
        return p

    def union(n1, n2):
        p1, p2 = find(n1), find(n2)
        if p1 == p2:
            return
        if rank[p1] > rank[p2]:
            par[p2] = p1
            rank[p1] += rank[p2]
        else:
            par[p1] = p2
            rank[p2] += rank[p1]

    for eq in equations:
        if eq[1] == "=":
            union(ord(eq[0]) - ord("a"), ord(eq[3]) - ord("a"))
    for eq in equations:
        if eq[1] == "!" and find(ord(eq[0]) - ord("a")) == find(ord(eq[3]) - ord("a")):
            return False
    return True


if __name__ == "__main__":
    assert equations_possible(["a==b", "b!=a"]) is False
    assert equations_possible(["b==a", "a==b"]) is True
    assert equations_possible(["a!=b"]) is True
    assert equations_possible(["a!=a"]) is False  # a letter is always equal to itself
    assert equations_possible(["a==b", "b==c", "a==c"]) is True
    assert equations_possible(["a==b", "b!=c", "c==a"]) is False  # a = b through c
    assert equations_possible(["a!=c", "a==b", "b==c"]) is False  # the "!=" comes before the equalities
    assert equations_possible(["c==c", "b==d", "x!=z"]) is True
    assert equations_possible(["a==b", "c==d", "a!=d"]) is True  # two separate groups
    assert equations_possible(["a==b", "c==d", "b==c", "a!=d"]) is False  # the groups get joined

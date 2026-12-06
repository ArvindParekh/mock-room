# Coding patterns

**Why this area:** coding is still the gate at almost every company type. Big Tech new-grad loops are almost all
coding plus behavioral, and most startups open with one or two LeetCode-style rounds. The problems themselves run
through the daily queue (`scripts/today.py`). These units are the *understanding* behind them: one session per
pattern, right before the queue reaches that category. Each session can leave a one-page note in `map/notes/`
(format in `map/notes/README.md`).

**Proving a pattern** (unless the unit says otherwise): state its invariant in one sentence, then solve one
unseen Medium from that category cold in 25 minutes, talking. Run it as a Mock Room coding round with the unit
selected; the room picks an unseen problem from that category. No hints and Lean hire or better counts.

---

## `dsa-protocol` The interview protocol, out loud (1 h)
**Why it matters:** big-tech coding rubrics, as ex-interviewers describe them (Hello Interview's Meta guides,
interviewing.io), score four things: problem solving, coding, verification and communication. Half of that isn't
about finding the answer, so a correct solution typed in silence leaves the interviewer no evidence for two of the
four.
**Learn from:** this unit, then the rubric in `mockroom/prompts/coding.md` (what the interviewer is told to note).
**The core ideas:**
- The order is fixed: restate with a small example; ask about input size and edge cases; brute force and its
  complexity; find where the brute force wastes work; a better idea and its complexity; get a nod; code; walk an
  example by hand and run the edge cases; state the final complexity.
- Input size tells you the target. Python runs roughly 10^6 to 10^7 simple operations per second (10^7 loop additions take a few seconds on a typical laptop), so n up to 20 allows 2^n,
  up to about 3,000 allows n², and 10^5 or more needs n log n or n.
- Narrate decisions, not keystrokes: "I'll keep a map from value to index, because I need the complement in O(1)."
- Test like the interviewer will: the given example, then empty or one element, duplicates, negatives, the largest
  input.
**Practice it:** the Mock Room's Protocol page (`#/protocol`, `scripts/protocol.py`). Edge hunts every day (three
minutes: write only the tests for a problem, and see which almost-right solutions they catch; the misses add up into
your edge list's blind spots), and the two 12-minute spoken drills: **Opening** (minutes 0 to 12) and **Testing**
(minutes 32 to 40, on an almost-right solution). Every coding round's report also lays the protocol on its minutes.
**Stop here:** you're done when the protocol is a habit. Interview books add tips, not new structure.
**Prove it:** a Mock Room coding round (`dsa-protocol` as the topic) with verification and communication both 3 or
higher.

## `dsa-practical` Easy practical questions: strings, formatting, records (0.75 h)
**Why it matters:** startup first rounds are often easy practical questions: formatting a table of numbers, or turning a list of record dicts into a CSV string. Easy questions are failed on edge cases and speed, not on
ideas.
**Learn from:** this unit, the Python reps (`py-format`, `py-join-lines`, `py-dict-get`), and the Python docs for
[`csv`](https://docs.python.org/3/library/csv.html) to see which cases it handles for you.
**The core ideas:**
- Split it into small pure functions (collect the headers, format one row, join), and test each on the smallest
  case.
- Build strings with `"".join(parts)`, not `+=` in a loop (each `+=` can copy the whole string, giving n² time).
  Use `str.rjust`, `ljust` and `center` for patterns.
- Data-shape edge cases: empty input, a missing key, an extra key, values that need quoting (a comma, a quote, a
  newline), mixed types.
- Say the output format back before coding. Most easy-round failures are format misreads.
**Stop here:** at RFC 4180 quoting rules. Nobody asks about encodings or dialects.
**Prove it:** a records-to-CSV function (headers from every record, missing keys empty, quoting for commas, quotes
and newlines) with your own tests passing in under 25 minutes from a blank file, plus one Mock Room coding round with
the problem set to company-style, at Lean hire or better.

## `dsa-sim` Simulation: walk a grid, draw the picture, then print it (0.75 h)
**Why it matters:** simulation questions (walk a grid and print what you drew) come up in first rounds, and it's easy
to say the right walk out loud and still not get it into code. Spirals, robots, bouncing balls, falling stones, Game of Life and word wrap are all the
same problem: no trick, just a process run step by step. It's the one kind of question you can't pattern-match, so
the tool has to be general.
**Learn from:** the Reps block `grid-walk` and its two variants (read a spiral, fill one, draw one). On LeetCode:
Spiral Matrix, Spiral Matrix II, Zigzag Conversion, Game of Life.
**The core ideas:**
- Do it by hand on the smallest case, and watch what your finger keeps track of. That's the state: a position
  `(r, c)`, a direction, and what's already done. Write those as variables first.
- Directions are a list of four vectors, each a quarter turn from the last, so turning is `d = (d + 1) % 4`.
- Each step: look ahead, and turn if the cell ahead is off the grid or taken. Then decide the stop: a count of
  cells, or "boxed in after turning".
- A picture is built in a grid in memory, then printed once. Working out each printed character from a formula on
  `(r, c)` needs one case per ring, and that's where people get stuck.
- Get one part running first (the outer ring, one command, one step) and run it. Then the rest.
**Stop here:** at simulations that need a period or a closed form for huge step counts (that's math, not this).
**Prove it:** Spiral Matrix redone from blank with no hints, then `grid-walk--draw` from a blank signature in under 8
minutes.

## `dsa-python` Python fluency for interviews (2 h)
**Why it matters:** if you're coming from Java or another language, interviewing in Python is usually the fastest
option, but in a 45-minute round, not knowing `Counter` or how `heapq` orders tuples costs minutes and looks like inexperience. This is vocabulary, not ideas.
**Learn from:** [NeetCode](https://neetcode.io)'s [Python for Coding Interviews](https://www.youtube.com/watch?v=0K_eZGS5NsU)
(26 min; type along in a `python3` shell), then the Python reps (`reps/python/`), then the
[collections](https://docs.python.org/3/library/collections.html) and
[heapq](https://docs.python.org/3/library/heapq.html) docs (the first screen of each).
**The core ideas:**
- `Counter` (counting), `defaultdict(list)` (grouping), `deque` (BFS queues: `popleft` is O(1), `list.pop(0)` is
  O(n)).
- `heapq` is a min-heap on a plain list; tuples compare element by element, so `(priority, index, item)` breaks ties
  and never compares items. Negate for a max-heap.
- `bisect_left` and `bisect_right` for sorted lists; `sorted(xs, key=lambda x: (-x.score, x.name))` for multi-key
  sorts.
- Slicing copies (`a[:]`), `enumerate`, `zip`, comprehensions, `float("inf")`, and `@cache` from `functools` for
  memoized recursion (with `sys.setrecursionlimit` when deep).
**Stop here:** at idioms you'd use in 45 minutes. Metaclasses and descriptors never come up.
**Prove it:** eight one-tool functions from memory in an empty file, 15 minutes, no docs (count with `Counter`,
group with `defaultdict`, BFS with `deque`, top-k with `heapq`, find with `bisect`, a multi-key sort, a comprehension,
a memoized recursion with `@cache`), each with a test that passes. Python only; BFS and top-k as patterns are proved
in `dsa-graphs` and `dsa-heap`.

## `dsa-arrays` Arrays and hashing: trading space for time (1 h)
**Why it matters:** the first category in every list, and the most common building block inside harder problems.
**Learn from:** [MIT 6.006 L4 Hashing](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/)
and L5 Linear Sorting (for bucket sort in Top K).
**The core ideas:**
- A hash map turns "have I seen x?" from a scan, O(n), into a lookup, O(1) expected. Most array speedups pay O(n)
  memory for exactly that.
- It's *expected* O(1) because a good hash spreads keys evenly; the worst case is O(n) when everything collides.
  Know this sentence; interviewers ask.
- Prefix sums: the sum of `a[i:j]` is `P[j] - P[i]`, so "subarray sums to k" becomes "have I seen the prefix
  `P - k`?", which is a hash-map question again.
- When values live in a small range, counting or bucket sort beats comparison sorting's n log n lower bound.
**Stop here:** at universal hashing and the proof of expected time. Know the idea, not the math.
**Prove it:** the standard check (invariant plus an unseen Medium cold).

## `dsa-twoptr` Two pointers and sliding window (1 h)
**Why it matters:** a staple at every level, and the second and third categories of the queue.
**Learn from:** [BCtCI's sliding windows chapter](https://bctci.co/free-chapters).
**The core ideas:** sorted order or a monotone window condition lets one pointer
move per step and discard a whole row or column of the pair grid, so n² pairs become n steps. One addition the queue
needs early (Sliding Window Maximum): a *monotonic deque* keeps the window's candidates in decreasing order, so the
front is always the maximum, and each index enters and leaves once, giving O(n).
**Stop here:** at variable windows with a monotone condition; windows whose validity isn't monotone need another
tool (prefix sums plus a hash map).
**Prove it:** the standard check, plus explaining why each pointer only ever moves forward.

## `dsa-stack` Stacks and monotonic stacks (1 h)
**Why it matters:** parsing, matching, "next greater element" and histogram-style problems. They're common, and they
look hard until you see the invariant.
**Learn from:** [BCtCI monotonic stacks](https://bctci.co/monotonic-stacks-and-queues); 6.006 L2 for the data
structure.
**The core ideas:**
- A stack holds the things still waiting for an answer, most recent on top.
- Monotonic stack: keep the stack sorted. When a new element breaks the order, it *is* the answer for everything it
  pops ("the first bar to my right that's shorter than me").
- Each index is pushed once and popped once, so the whole scan is O(n) even with the inner while loop (amortized
  analysis: count pushes, not loop iterations).
**Stop here:** at the monotonic stack itself. Its sliding-window cousin, the monotonic deque, is in `dsa-twoptr`.
**Prove it:** the standard check. Also: explain in 90 seconds why each pop finalizes that element's answer.

## `dsa-binsearch` Binary search as "find the first true" (1 h)
**Why it matters:** binary search is easy to describe and easy to get wrong (off-by-one errors, infinite loops), and
"binary search on the answer" problems hide it completely.
**Learn from:** [BCtCI binary search](https://bctci.co/free-chapters) and
[Errichto on binary search](https://www.youtube.com/watch?v=GU7DpgHINWQ).
**The core ideas:**
- Binary search works on any *monotone predicate*: false, false, ..., true, true. You're finding the boundary, and
  the array is just one case.
- Pick one invariant and never break it, for example "`lo` is always false, `hi` is always true". Then the loop is
  `while hi - lo > 1`, and the answer is `hi`. No off-by-one guessing.
- Binary search on the answer: if "can I finish with speed s?" is monotone in s, search s. (Koko eating bananas,
  shipping within D days.)
**Stop here:** at the boundary-predicate view. Exotic variants (fractional cascading, ternary search) don't come up
for new grads.
**Prove it:** the standard check, written with the `lo`/`hi` invariant stated first.

## `dsa-linkedlist` Linked lists: pointers, sentinels, fast and slow (0.75 h)
**Why it matters:** a quick filter question. Bugs here are pointer bugs, and drawing the list prevents them.
**Learn from:** 6.006 L2; draw every rewiring.
**The core ideas:**
- Draw boxes and arrows, and change one arrow at a time, saving `next` before you overwrite it.
- A dummy head node removes the "what if I delete the first node" special case.
- Fast and slow pointers: the fast one moves 2 steps, the slow one 1. They meet inside a cycle (Floyd), and slow
  ends at the middle.
**Stop here:** at doubly linked lists (you'll need one for LRU cache in `lld-classics`).
**Prove it:** the standard check, plus reverse a list in place on paper with no bugs.

## `dsa-trees` Trees: recursion as a contract (1.5 h)
**Why it matters:** trees are the most common category after arrays at big companies, and they teach the recursion
that backtracking and DP build on.
**Learn from:** 6.006 L6 Binary Trees (L7 AVL only for the idea of balancing).
**The core ideas:**
- Write down what `f(node)` returns, for example "the height of this subtree". Trust that it works on the children,
  combine their answers, and handle the empty tree. That's the whole method.
- When you need two things at once (height and diameter), return both, or keep one in an outer variable.
- BFS with a queue gives level order. A BST's in-order traversal is sorted, and many BST problems are that one fact.
**Stop here:** at AVL and red-black rotations: know *that* balancing keeps the height at log n, not how.
**Prove it:** the standard check, with the contract for `f` written as a comment before any code.

## `dsa-heap` Heaps and top-k (0.75 h)
**Why it matters:** top-k, k-way merge, scheduling and the running median all come up often, and the trick is
knowing when a heap beats sorting.
**Learn from:** 6.006 L8 Binary Heaps.
**The core ideas:**
- A heap gives the minimum in O(1), with push and pop in O(log n). Building one from a list is O(n).
- Top-k largest: keep a min-heap of size k and push everything through it. That's O(n log k), which beats sorting
  when k is much smaller than n. Python's `heapq` is a min-heap; negate values for a max-heap.
- Two heaps (a max-heap of the lower half, a min-heap of the upper half) give a running median.
**Stop here:** at decrease-key and Fibonacci heaps.
**Prove it:** the standard check.

## `dsa-backtrack` Backtracking: walking a search tree (1.5 h)
**Why it matters:** subsets, permutations, combinations and grid search. They're common at the Medium level, and the
complexity questions are predictable.
**Learn from:** [Erickson, Algorithms, ch 2](https://jeffe.cs.illinois.edu/teaching/algorithms/).
**The core ideas:**
- Draw the decision tree: every level is one choice. The code is choose, recurse, undo.
- Cost = the number of nodes times the work per node: subsets give 2^n leaves, permutations n!.
- Pruning cuts branches that can't succeed. Say why each pruning rule is safe.
**Stop here:** at memoizing a backtracking search; that's DP, the next units.
**Prove it:** the standard check, with the decision tree drawn for a size-3 input.

## `dsa-graphs` Graphs: BFS, DFS, topological sort, union-find (2 h)
**Why it matters:** grids, dependencies and connectivity. Graph problems are the most common "harder" Medium, and
a harder second round often means one of them.
**Learn from:** 6.006 L9 BFS and L10 DFS; [BCtCI union-find](https://bctci.co/union-find).
**The core ideas:**
- First, model it: what are the nodes and edges? A grid is a graph with up to four edges per cell.
- BFS visits nodes in order of distance, so it finds shortest paths when every edge costs the same. DFS gives
  reachability, components and cycle detection.
- Topological sort for dependencies (Kahn's algorithm: repeatedly take a node with in-degree 0). A cycle means no
  valid order.
- Union-find answers "are these connected?" while edges keep arriving, in nearly O(1) amortized per operation
  with path compression *and* union by rank or size (compression alone gives O(log n) amortized).
**Stop here:** at strongly connected components and max flow; they don't come up for new grads.
**Prove it:** the standard check, with the graph model stated before any code.

## `dsa-intervals` Intervals: sort, then sweep (0.75 h)
**Why it matters:** scheduling problems, Meeting Rooms among them (on the Blind 75 list).
**Learn from:** this unit plus 6.006 L3 (sorting).
**The core ideas:**
- Sort by start, then a single pass merges intervals whenever `next.start <= current.end`.
- "How many rooms?" is the maximum overlap: sweep the start and end events, or keep a min-heap of end times.
- "Remove the fewest intervals": sort by *end* and greedily keep each interval that starts at or after the end of
  the last one kept (touching intervals like [1, 2] and [2, 3] don't overlap).
  The exchange argument: the earliest-ending choice never blocks more than any other choice would.
**Stop here:** at interval trees.
**Prove it:** the standard check, plus the exchange argument said in two sentences.

## `dsa-dp1` Dynamic programming, 1-D, with SRTBOT (2 h)
**Why it matters:** DP is the category people fear most, and harder rounds use it. 6.006's SRTBOT recipe turns it
into a procedure instead of inspiration.
**Learn from:** 6.006 L15 (the SRTBOT recipe; use it on every DP) and L16.
**The core ideas:**
- DP is recursion where the same subproblems repeat. Cache them and the exponential tree becomes a table.
- SRTBOT: Subproblems (what does `dp[i]` mean, in words), Relation (how `dp[i]` uses smaller ones), Topological
  order (which to compute first), Base cases, Original problem (which entry is the answer), Time (subproblems times
  work each).
- Always start from the brute-force recursion. The DP state is whatever that recursion's arguments are.
**Stop here:** at bitmask DP and DP optimizations.
**Prove it:** the standard check, with all six SRTBOT parts written as comments before the code.

## `dsa-dp2` Dynamic programming, 2-D (1.5 h)
**Why it matters:** two strings or a grid: LCS, edit distance, unique paths, knapsack.
**Learn from:** 6.006 L16 LCS, L17, L18 Subset Sum.
**The core ideas:** same recipe, with two indices: `dp[i][j]` is usually "the answer for prefixes `a[:i]` and
`b[:j]`". Draw the table and fill it by hand for a tiny input before coding. Space usually drops to one row.
**Stop here:** at the same line as `dsa-dp1`.
**Prove it:** the standard check.

## `dsa-tries` Tries (0.5 h)
**Why it matters:** prefix search, autocomplete, and Word Search II. Two of the Blind 75 are tries.
**Learn from:** this unit.
**The core ideas:** a tree with one character per edge, so insert and lookup cost O(length of the word), whatever
the dictionary's size. Use one when the questions are about prefixes, which hashing can't answer cheaply.
**Stop here:** at compressed tries (radix trees).
**Prove it:** the standard check.

## `dsa-greedy` Greedy and exchange arguments (1 h)
**Why it matters:** greedy solutions are short, and interviewers ask "why is that correct?"
**Learn from:** [Erickson ch 4](https://jeffe.cs.illinois.edu/teaching/algorithms/).
**The core ideas:** a greedy choice needs a proof. The usual one is an exchange argument: take any optimal solution
and swap in the greedy choice without making it worse. If you can't argue it, look for a counterexample, then fall
back to DP.
**Stop here:** at matroids.
**Prove it:** the standard check, with the exchange argument stated.

## `dsa-shortest` Shortest paths: Dijkstra and Bellman-Ford (1 h)
**Why it matters:** weighted paths, network delay, Cheapest Flights. Less common for new grads, but predictable.
**Learn from:** 6.006 L11 to L14.
**The core ideas:**
- Dijkstra is BFS with a priority queue. It needs non-negative weights, because then a node's distance is final
  when it's popped.
- Bellman-Ford relaxes every edge in rounds. After k rounds, it knows the best paths with at most k edges, *if*
  each round relaxes from a copy of the previous round's distances (in place, one round can chain several edges).
  "At most k stops" means k + 1 edges, so Cheapest Flights takes k + 1 rounds, each from a copy.
**Stop here:** at A* and all-pairs algorithms.
**Prove it:** the standard check.

## `dsa-bits` Bit manipulation and math (0.75 h)
**Why it matters:** low. A handful of Blind 75 problems, and rare in new-grad loops. Do it last.
**Learn from:** this unit.
**The core ideas:** XOR cancels equal values; `x & (x - 1)` clears the lowest set bit; masks select bits. Python
integers never overflow, so problems that assume 32-bit integers need an explicit mask.
**Stop here:** right here.
**Prove it:** the standard check on one problem.

## `dsa-sorting` Sorting and selection: merge sort, quicksort, quickselect (1 h)
**Why it matters:** quick follow-ups ("what does `sorted` cost and why?", "can you do k-th largest without sorting?")
and the reason many O(n log n) solutions are what they are. Not a NeetCode category, so it gets its own unit.
**Learn from:** [Erickson, Algorithms, ch 1](https://jeffe.cs.illinois.edu/teaching/algorithms/) (recursion: merge
sort, quicksort, selection) and MIT 6.006 L3.
**The core ideas:** merge sort splits, sorts halves, merges: O(n log n) always, stable, O(n) extra space. Quicksort
partitions around a pivot: O(n log n) expected with a random pivot, O(n²) worst case, in place. Comparison sorting
can't beat n log n (there are n! orders to tell apart). Quickselect partitions and recurses into one side only:
O(n) expected for the k-th element. Stable means equal keys keep their order, which is what makes sorting by one key
then another work. Python's `sorted` is Timsort: stable, O(n log n), fast on partly sorted data.
**Stop here:** at introselect and median-of-medians details.
**Prove it:** implement quickselect for Kth Largest Element from a blank file in 20 minutes, and explain its expected
O(n) in two sentences.

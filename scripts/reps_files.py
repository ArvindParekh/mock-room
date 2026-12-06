"""Reading a rep's file: its notes, the starter the user gets, and the names its tests call.

A rep is one Python file in reps/python/ or reps/blocks/. Its module docstring holds the title (first line) and the
notes, as `key: value` fields; `key lines:` and `mistakes:` are lists of `- ` items. Below the docstring:

    # --- given ---     optional: code the user gets as is (ListNode, build_tree, ...), copied into their starter
    # --- task ---      the reference solution: the def and class lines the user must fill in, with their docstrings
    if __name__ == "__main__":
        assert ...      the tests, run on their code one at a time by mockroom/judge_harness.py

Their starter is the given code plus each task function's signature and docstring, with nothing in the body, so the
file runs (a docstring is a whole body) and returns None until the user writes it.
"""
import ast
import re
import textwrap

GIVEN, TASK = "# --- given ---", "# --- task ---"
# mutants: a set's planted mistakes, `old` => `new`, for scripts/sets.py check (never shown to them).
LISTS = {"key lines", "mistakes", "mutants"}
# Only these start a field, so a wrapped line that happens to begin "the stack: ..." stays part of its sentence.
# A raw field keeps its lines as written (blank lines, indented examples): a drill's problem statement, laid out the way
# a problem page lays it out. Put it last, before the lists, since any line that looks like a field ends it.
RAW = {"prompt"}
FIELDS = {"id", "order", "patterns", "needs", "minutes", "problem", "why here", "shape", "variant of", "twin of", "signals",
          "written for"} | LISTS | RAW
FIELD = re.compile(r"^(" + "|".join(sorted(map(re.escape, FIELDS), key=len, reverse=True)) + r"):\s*(.*)$")


class RepError(ValueError):
    pass


def parse_notes(doc):
    """The docstring's title and fields. List fields come back as lists of strings, others as strings."""
    lines = (doc or "").strip("\n").splitlines()
    if not lines:
        raise RepError("no docstring")
    out = {"title": lines[0].strip()}
    key, cur = None, None
    for raw in lines[1:]:
        line = raw.rstrip()
        m = FIELD.match(line)
        if m:
            key = m.group(1)
            if key in LISTS:
                out[key] = []
                cur = None
            elif key in RAW:
                out[key] = [m.group(2)] if m.group(2).strip() else []
            else:
                out[key] = m.group(2).strip()
            continue
        if key in RAW:
            out[key].append(line)
            continue
        if not line.strip():
            continue
        if key in LISTS:
            if line.lstrip().startswith("- "):
                cur = line.lstrip()[2:].strip()
                out[key].append(cur)
            elif out[key]:
                out[key][-1] = (out[key][-1] + " " + line.strip()).strip()
        elif key:
            out[key] = (out[key] + " " + line.strip()).strip()
    for k in RAW & out.keys():
        out[k] = textwrap.dedent("\n".join(out[k])).strip("\n")
    return out


def split(src):
    """(given code, task code) as text. The task section runs to the end of the file (tests included)."""
    if TASK not in src:
        raise RepError(f"no {TASK!r} line")
    head, task = src.split(TASK, 1)
    given = head.split(GIVEN, 1)[1].strip("\n") if GIVEN in head else ""
    return given, task


def _header_and_doc(node, lines):
    """A def or class: its header lines and, if it has one, its docstring's lines (as written)."""
    body0 = node.body[0]
    has_doc = (isinstance(body0, ast.Expr) and isinstance(body0.value, ast.Constant)
               and isinstance(body0.value.value, str))
    start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
    head_end = body0.lineno - 1
    # A one-line def ("def f(): return 1") has its body on the header line.
    if head_end <= node.lineno - 1:
        raise RepError(f"put {node.name}'s body on its own lines")
    header = lines[start:head_end]
    doc = lines[body0.lineno - 1:body0.end_lineno] if has_doc else []
    if has_doc and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        # An indented empty line under the docstring: the body's first line, so the user starts typing in place.
        doc = doc + [lines[body0.lineno - 1][:len(lines[body0.lineno - 1]) - len(lines[body0.lineno - 1].lstrip())]]
    return header, doc, has_doc


def imports(src):
    """The file's own top-level import statements (above the given and task sections), as written. They go in their
    starter too, the way LeetCode's editor has the standard library already imported, so a rep drills the code, not
    the import line. Read with ast, so a docstring line that happens to start with "from" isn't taken for one."""
    head = src.split(GIVEN, 1)[0].split(TASK, 1)[0]
    lines = head.splitlines()
    return ["\n".join(lines[n.lineno - 1:n.end_lineno]) for n in ast.parse(head).body
            if isinstance(n, (ast.Import, ast.ImportFrom))]


def starter(src):
    """The file the user starts from: the imports, the given code, then every task def and class with its docstring and
    no body."""
    given, task = split(src)
    tree = ast.parse(task)
    lines = task.splitlines()
    parts = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            header, doc, has_doc = _header_and_doc(node, lines)
            if not has_doc:
                raise RepError(f"{node.name} needs a docstring: it's the task the user reads")
            parts.append("\n".join(header + doc) + "\n")
        elif isinstance(node, ast.ClassDef):
            header, doc, has_doc = _header_and_doc(node, lines)
            out = header + doc
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    h, d, has = _header_and_doc(sub, lines)
                    if not has:
                        raise RepError(f"{node.name}.{sub.name} needs a docstring")
                    out += [""] + h + d
            if len(out) == len(header):
                raise RepError(f"class {node.name} needs a docstring or methods")
            parts.append("\n".join(out) + "\n")
    if not parts:
        raise RepError("the task section defines nothing")
    return _head(src, given) + "\n\n".join(parts)


def _head(src, given):
    """What comes before the task in their starter: the imports, then the given code."""
    imp = imports(src)
    return ("\n".join(imp) + "\n\n\n" if imp else "") + ((given + "\n\n\n") if given else "")


def cursor_line(src):
    """The 1-based line of the starter where the user starts typing: the first task function's (or method's) body."""
    text = starter(src)
    given, task = split(src)
    tree = ast.parse(task)
    lines = task.splitlines()
    for node in tree.body:
        fn = node if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else next(
            (n for n in getattr(node, "body", []) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
        if fn:
            header, doc, _ = _header_and_doc(fn, lines)
            # This def's header, looked for only after the imports and given code (which may hold an equal line),
            # then down past its docstring to the indented body line.
            out = text.splitlines()
            skip = len(_head(src, given).splitlines())
            for i in range(skip, len(out)):
                if out[i] == header[0]:
                    return i + len(header) + len(doc)
            break
    return len(text.splitlines())


def first_task(src):
    """The name the user's asked to write: the task section's first def or class."""
    _, task = split(src)
    for node in ast.parse(task).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return node.name
    return ""


def api(src):
    """Every top-level name the tests may call: the given code's and the task's defs and classes."""
    given, task = split(src)
    names = []
    for part in (given, task):
        for node in ast.parse(part).body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(node.name)
    return names


def reference(src):
    """The whole file is the reference the tests run against (given code included)."""
    return src


def tests(src):
    """How many asserts the main block has (each is one test)."""
    tree = ast.parse(src)
    for node in tree.body:
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__"):
            return sum(1 for n in node.body for m in ast.walk(n) if isinstance(m, ast.Assert))
    return 0


def load(path):
    """A rep file as data: {id, title, notes..., minutes, order, starter, api, tests, src}."""
    src = path.read_text()
    tree = ast.parse(src)
    notes = parse_notes(ast.get_docstring(tree, clean=False))
    rid = notes.get("id") or path.stem
    if rid != path.stem:
        raise RepError(f"{path.name}: id {rid!r} doesn't match the file name")
    try:
        minutes = float(notes.get("minutes") or 0)
        order = int(notes.get("order") or 0)
    except ValueError as e:
        raise RepError(f"{path.name}: {e}")
    if minutes <= 0:
        raise RepError(f"{path.name}: minutes must be a positive number")
    rep = {
        "id": rid, "title": notes["title"], "minutes": minutes, "order": order,
        "patterns": [p.strip() for p in (notes.get("patterns") or "").split(",") if p.strip()],
        "needs": [p.strip() for p in (notes.get("needs") or "").split(",") if p.strip()],
        "problem": notes.get("problem") or "",
        "shape": notes.get("shape") or "", "why": notes.get("why here") or "",
        "key_lines": notes.get("key lines") or [], "mistakes": notes.get("mistakes") or [],
        "starter": starter(src), "api": api(src), "tests": tests(src), "src": src,
        # A variant ("grid-dfs--max-area") is the same idea bent the way an interviewer bends it; it shares its base
        # rep's schedule, and a recall rotates through them, so the idea is practiced, not one function recited.
        "variant_of": (notes.get("variant of") or "").strip(),
        # A twin ("grid-flood-bfs", twin of grid-dfs) is the same problem done the other way, DFS or BFS: its own
        # rep with its own clock and schedule, served right after the one it twins.
        "twin_of": (notes.get("twin of") or "").strip(),
        # Python reps: a regular expression matched against Pair's journal (their questions and the errors it
        # explained); a match pulls the rep forward, because that's the tool the user just reached for.
        "signals": (notes.get("signals") or "").strip(),
        # A rep the Mock Room's coach wrote for one round's mistake (mockroom/coach.py): that round's folder name.
        "written_for": (notes.get("written for") or "").strip(),
        # A set's problem statement (reps/sets/<id>/), shown on the page beside the editor instead of in the docstring.
        "prompt": notes.get("prompt") or "",
    }
    if rep["variant_of"] and rep["twin_of"]:
        raise RepError(f"{path.name}: a rep is a variant or a twin, not both")
    if rep["variant_of"] and not rid.startswith(rep["variant_of"] + "--"):
        raise RepError(f"{path.name}: a variant's id must be <base>--<name>")
    if rep["signals"]:
        try:
            re.compile(rep["signals"], re.I)
        except re.error as e:
            raise RepError(f"{path.name}: signals isn't a valid regular expression ({e})")
    if not rep["tests"]:
        raise RepError(f"{path.name}: no asserts under if __name__ == '__main__'")
    try:  # a starter that doesn't parse can never pass, so it's a broken rep, not a hard one
        compile(rep["starter"], "solution.py", "exec")
    except SyntaxError as e:
        raise RepError(f"{path.name}: its starter doesn't parse ({e.msg}, line {e.lineno})")
    rep["name"] = first_task(src)
    return rep

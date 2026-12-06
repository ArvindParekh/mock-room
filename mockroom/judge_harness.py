"""Runs the answer key's tests on their final code, one test at a time. review.py starts it in the room's sandbox.

    python3 judge_harness.py candidate.py reference.py api_names.json result.json [--per-test SECONDS] [--stop-on-hang]

The tests are the statements in the reference's `if __name__ == "__main__":` block. A statement holding an `assert`
is one test (a loop of asserts is one test); any other statement is setup. Each test runs against their code alone:
their definitions, plus the reference's imports. A test that uses a function or class only the reference defines (a
helper of its own, a brute-force oracle) tests the reference, not them, so it's skipped, and so is a test that needs
the result of skipped setup.

Their own top-level code runs first, the way it would in their file, with its output discarded. If it raises, whatever
the user defined before that line still counts. The result is written as json to the last argument.
"""
import ast
import contextlib
import io
import json
import signal
import sys

PER_TEST_SECONDS = 6
STOP_ON_HANG = False  # --stop-on-hang (reps): after a test that never finishes, the rest aren't run


def candidate_line(exc, candidate_src):
    """The line of their code where an exception came from (the deepest frame in solution.py), as (number, text)."""
    if isinstance(exc, SyntaxError) and exc.filename == "solution.py" and exc.lineno:
        n = exc.lineno
    else:
        n, tb = None, exc.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == "solution.py":
                n = tb.tb_lineno
            tb = tb.tb_next
    if not n:
        return None
    lines = candidate_src.splitlines()
    return {"line": n, "code": lines[n - 1].strip()[:160] if 0 < n <= len(lines) else ""}


class TooSlow(Exception):
    pass


def _alarm(*_):
    raise TooSlow()


# A time limit per test. SIGALRM where the OS has one; Windows has none, so there a timer thread raises the exception
# in the main thread with PyThreadState_SetAsyncExc, which CPython checks between bytecodes as it checks for signals.
# Neither interrupts one long C call; the room's own timeout on the whole process covers that.
if hasattr(signal, "SIGALRM"):
    def arm(seconds):
        signal.setitimer(signal.ITIMER_REAL, seconds)

    def disarm():
        signal.setitimer(signal.ITIMER_REAL, 0)
else:
    import ctypes
    import threading
    _armed = {"gen": 0}

    def arm(seconds):
        _armed["gen"] += 1
        gen, main = _armed["gen"], threading.main_thread().ident

        def fire():
            if _armed["gen"] == gen:  # not disarmed (or re-armed) since
                ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(main), ctypes.py_object(TooSlow))
        t = threading.Timer(seconds, fire)
        t.daemon = True
        t.start()

    def disarm():
        _armed["gen"] += 1



def short(v, n=240):
    s = repr(v)
    return s if len(s) <= n else s[:n] + "…"


def names_in(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def assigned(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
    return out


def main_block(tree):
    for node in tree.body:
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name)
                and node.test.left.id == "__name__"):
            return node.body
    return []


def run(candidate_src, ref_src, api):
    ref = ast.parse(ref_src)
    ref_defs = {n.name for n in ref.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    ref_defs |= {t.id for n in ref.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    ns = {"__name__": "his_solution", "__builtins__": __builtins__}
    load_error, load_where, hung = "", None, False
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            exec(compile(candidate_src, "solution.py", "exec"), ns)
        except BaseException as e:  # SystemExit, a crash in their own call at the bottom: keep what the user defined
            load_error = f"{type(e).__name__}: {e}"
            load_where = candidate_line(e, candidate_src)
        for node in ref.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                try:
                    exec(compile(ast.Module([node], []), "reference.py", "exec"), ns)
                except Exception:
                    pass
    # The reference's own names that aren't the problem's API (the pad's signatures): tests using them are skipped.
    # Without a signature on the pad, the API is whatever both of them define.
    api = set(api) or {n for n in ref_defs if n in ns}
    foreign = ref_defs - api
    missing = [n for n in sorted(api) if n not in ns]
    # Setup that failed: tests needing a foreign name's result are skipped (tainted); tests needing their code's
    # result, which their code failed to produce, fail with the reason (broken).
    tainted, broken, tests = set(), {}, []
    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, _alarm)
    for node in main_block(ref):
        src = ast.get_source_segment(ref_src, node) or ast.unparse(node)
        if hung:
            if any(isinstance(n, ast.Assert) for n in ast.walk(node)):
                tests.append({"src": src, "status": "error", "detail": "not run: an earlier test never finished"})
            continue
        used = names_in(node)
        is_test = any(isinstance(n, ast.Assert) for n in ast.walk(node))
        skip = (used & foreign) or (used & tainted)
        if skip:
            tainted |= assigned(node)
            if is_test:
                tests.append({"src": src, "status": "skipped", "detail": "uses " + ", ".join(sorted(skip))})
            continue
        if used & set(broken):
            why = broken[sorted(used & set(broken))[0]]
            broken.update({t: why for t in assigned(node)})
            if is_test:
                tests.append({"src": src, "status": "error", "detail": why})
            continue
        out = io.StringIO()
        runnable = captured(node)
        arm(PER_TEST_SECONDS)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                exec(compile(runnable, "tests.py", "exec"), ns)
            disarm()
            if is_test:
                tests.append({"src": src, "status": "passed", "detail": ""})
        except AssertionError:
            disarm()
            tests.append({"src": src, "status": "failed", "detail": explain(node, ns)})
        except BaseException as e:
            disarm()
            why = (f"too slow: didn't finish in {PER_TEST_SECONDS:g} s (a loop that never ends, or far too much work)"
                   if isinstance(e, TooSlow) else f"{type(e).__name__}: {e}"[:300])
            hung = hung or (STOP_ON_HANG and isinstance(e, TooSlow))
            if is_test:
                t = {"src": src, "status": "error", "detail": why}
                where = None if isinstance(e, TooSlow) else candidate_line(e, candidate_src)
                if where:
                    t.update(where)
                tests.append(t)
            else:
                # Setup that runs their code and fails: the tests that need its result fail for the same reason.
                broken.update({t: "its setup failed: " + why for t in assigned(node)})
    out = {"tests": tests, "load_error": load_error, "missing": missing}
    if load_where:
        out["load_line"] = load_where
    return out


_GOT, _WANT = "__judge_got", "__judge_want"
_SHAPES = (ast.Eq, ast.NotEq, ast.Is, ast.IsNot)


def _simple(node):
    """`assert a OP b` with one ==, !=, is or is not: the shape whose two sides can be shown."""
    return (isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1
            and isinstance(node.test.ops[0], _SHAPES))


def captured(node):
    """The test as it runs: for `assert a OP b`, both sides are evaluated once, in order, into two names, then
    compared. So the explanation of a failure reads the values the test saw, instead of running their code again
    (a second call of a stateful method gives a different answer, and a slow one could hang outside the timer)."""
    if not _simple(node):
        return ast.Module([node], [])
    t = node.test
    body = [ast.Assign([ast.Name(_GOT, ast.Store())], t.left),
            ast.Assign([ast.Name(_WANT, ast.Store())], t.comparators[0]),
            ast.Assert(ast.Compare(ast.Name(_GOT, ast.Load()), t.ops, [ast.Name(_WANT, ast.Load())]), node.msg)]
    for n in body:
        ast.copy_location(n, node)
    return ast.fix_missing_locations(ast.Module(body, []))


def explain(node, ns):
    """For a failed `assert a == b` (or !=, is, is not): what their code gave and what was expected, as the test saw
    them. Any other shape says only that it failed."""
    asserts = [n for n in ast.walk(node) if isinstance(n, ast.Assert)]
    if len(asserts) != 1 or node is not asserts[0]:
        return "an assertion inside failed"
    if not _simple(node) or _GOT not in ns:
        return "assertion is false"
    got, want = ns[_GOT], ns[_WANT]
    if isinstance(node.test.ops[0], (ast.Eq, ast.Is)):
        return f"got {short(got)}, expected {short(want)}"
    return f"got {short(got)}, expected anything but {short(want)}"


if __name__ == "__main__":
    his_path, ref_path, api_path, out_path = sys.argv[1:5]
    rest = sys.argv[5:]
    if "--per-test" in rest:
        PER_TEST_SECONDS = float(rest[rest.index("--per-test") + 1])
    STOP_ON_HANG = "--stop-on-hang" in rest
    with open(his_path) as f:
        candidate = f.read()
    with open(ref_path) as f:
        reference = f.read()
    with open(api_path) as f:
        api_names = json.load(f)
    try:
        result = run(candidate, reference, api_names)
    except SyntaxError as e:
        result = {"tests": [], "load_error": f"SyntaxError: {e}", "missing": []}
        where = candidate_line(e, candidate)
        if where:
            result["load_line"] = where
    with open(out_path, "w") as f:
        json.dump(result, f)

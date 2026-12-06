"""Runs one set of tests against one implementation, each test on its own, and says which failed.

    python3 -I harness.py impl.py tests.py NAME result.json

impl.py defines NAME (the reference, or an almost-right version of it). tests.py is their file of asserts, or a hidden
suite: each top-level statement holding an `assert` is one test; any other top-level statement is setup and runs in
order, in the same namespace (a helper, an `expected = ...`). Each test gets a time limit, so an almost-right version
that loops forever fails that test instead of hanging the check.

The result, as json: {"load_error": str|None, "tests": [{"line": n, "src": text, "status": passed|failed|error|
timeout, "detail": text, "got": repr of the call's value when the assert compares a call}]}.
"""
import ast
import json
import signal
import sys

PER_TEST = 2


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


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
                ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(main), ctypes.py_object(Timeout))
        t = threading.Timer(seconds, fire)
        t.daemon = True
        t.start()

    def disarm():
        _armed["gen"] += 1



def main():
    impl_path, tests_path, name, out_path = sys.argv[1:5]
    sys.setrecursionlimit(10000)
    impl_src = open(impl_path).read()
    tests_src = open(tests_path).read()
    ns = {"__name__": "__drill__"}
    out = {"load_error": None, "tests": []}
    try:
        exec(compile(impl_src, "impl.py", "exec"), ns)
        if name not in ns:
            raise NameError(f"{name} isn't defined")
    except Exception as e:  # a broken implementation fails every test, which the checker reports
        out["load_error"] = f"{type(e).__name__}: {e}"
        json.dump(out, open(out_path, "w"))
        return
    try:
        tree = ast.parse(tests_src)
    except SyntaxError as e:
        out["load_error"] = f"SyntaxError in your tests, line {e.lineno}: {e.msg}"
        json.dump(out, open(out_path, "w"))
        return
    lines = tests_src.splitlines()
    if hasattr(signal, "SIGALRM"):
        signal.signal(signal.SIGALRM, _alarm)
    for node in tree.body:
        src = "\n".join(lines[node.lineno - 1:node.end_lineno]).strip()
        is_test = any(isinstance(n, ast.Assert) for n in ast.walk(node))
        code = compile(ast.Module(body=[node], type_ignores=[]), "tests.py", "exec")
        rec = {"line": node.lineno, "src": src[:300]}
        arm(PER_TEST)
        try:
            exec(code, ns)
            rec["status"] = "passed"
        except Timeout:
            rec.update(status="timeout", detail=f"still running after {PER_TEST} s")
        except AssertionError:
            rec.update(status="failed", detail="assert failed")
        except Exception as e:
            rec.update(status="error", detail=f"{type(e).__name__}: {e}"[:300])
        finally:
            disarm()
        # What the call actually returned, so a wrong expectation shows the right one ("it returns 0, not 1").
        if rec["status"] != "passed" and isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare):
            arm(PER_TEST)
            try:
                rec["got"] = repr(eval(compile(ast.Expression(node.test.left), "tests.py", "eval"), ns))[:200]
            except BaseException:
                pass
            finally:
                disarm()
        if is_test:
            out["tests"].append(rec)
        elif rec["status"] != "passed":
            # Setup that fails takes the tests that need it down too; say where.
            out["tests"].append({**rec, "setup": True})
    json.dump(out, open(out_path, "w"))


if __name__ == "__main__":
    main()

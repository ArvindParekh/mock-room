"""The few places Windows and macOS/Linux differ, kept in one module so the rest of the room reads the same on both.

- Child processes: on POSIX each run gets its own session (so killing the group takes everything it started) and
  setrlimit caps; Windows has neither, so a run gets its own process group and `taskkill /T` takes the tree. The
  wall-clock timeouts the callers already apply are the real guard on both.
- A child's environment: the room starts code with a minimal environment on purpose, but on Windows a Python or Node
  process can't even start without SYSTEMROOT and a few other variables.
- Finding `claude`: CreateProcess runs only .exe files. Claude Code's native installer gives claude.exe, but an npm
  install gives a claude.cmd shim, and cmd.exe would re-parse every argument (prompts included), so the shim is
  bypassed and its cli.js run with node directly.
- Text: Windows Pythons default to the ANSI code page for open() and pipes; the room's files and Claude's output are
  UTF-8. utf8_mode() re-executes the server in Python's UTF-8 mode before anything is read.
"""
import contextlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

WINDOWS = os.name == "nt"


def extend_path():
    """Add the usual install folders of claude and node to PATH when they exist but aren't on it. A shortcut starts
    the room with Explorer's environment, which can predate an install that just added them."""
    home = Path.home()
    if WINDOWS:
        extra = [home / ".local" / "bin", Path(os.environ.get("APPDATA", home)) / "npm",
                 Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "nodejs",
                 Path(os.environ.get("LOCALAPPDATA", home)) / "Programs" / "nodejs"]
    else:
        extra = [home / ".local" / "bin", home / ".claude" / "local", Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    have = os.environ.get("PATH", "").split(os.pathsep)
    add = [str(p) for p in extra if p.is_dir() and str(p) not in have]
    if add:
        os.environ["PATH"] = os.pathsep.join([*have, *add])


def utf8_mode():
    """Re-run this process in UTF-8 mode on Windows (a no-op elsewhere, and once it's on)."""
    if WINDOWS and not sys.flags.utf8_mode:
        os.environ["PYTHONUTF8"] = "1"
        sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))


def sandbox(limits=None):
    """Popen keyword arguments for a child the room may have to kill along with anything it started."""
    if WINDOWS:
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    kw = {"start_new_session": True}
    if limits:
        kw["preexec_fn"] = limits
    return kw


def kill_tree(proc):
    """Kill a child started with sandbox() and everything it started. Safe to call when it has already exited."""
    if WINDOWS:
        if proc.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


_WINDOWS_ENV = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC", "USERPROFILE", "APPDATA",
                "LOCALAPPDATA", "PROGRAMDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE")


def child_env(env):
    """`env` plus what a process needs to start at all on this OS."""
    if WINDOWS:
        return {**{k: os.environ[k] for k in _WINDOWS_ENV if k in os.environ}, **env}
    return env


def command(prog):
    """The argv prefix that runs `prog`, a name on PATH or a path."""
    if prog.endswith(".py"):  # the test stand-in for claude; Windows can't run a script by its shebang
        return [sys.executable, prog] if WINDOWS else [prog]
    if not WINDOWS:
        return [prog]
    found = shutil.which(prog) or prog
    if found.lower().endswith((".cmd", ".bat")):
        cli = Path(found).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "cli.js"
        node = shutil.which("node")
        if cli.exists() and node:
            return [node, str(cli)]
    return [found]


def link_dir(link, target):
    """A directory link that needs no special rights: a junction on Windows (symlinks need admin or developer mode)."""
    if WINDOWS:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@contextlib.contextmanager
def text_file(text):
    """A temporary file holding `text`, for flags like --system-prompt-file. Windows caps a whole command line at
    32,767 characters, and a scorer's system prompt alone can pass that."""
    fd, path = tempfile.mkstemp(prefix="mockroom-", suffix=".md")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    try:
        yield path
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

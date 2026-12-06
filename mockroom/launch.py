#!/usr/bin/env python3
"""Opens the Mock Room in its own app window, starting the server first if it isn't running.

The desktop and Start-menu shortcuts run this (with pythonw on Windows, so no console window stays open).

    python mockroom/launch.py                 # home
    python mockroom/launch.py reps            # a page: today, problems, reps, protocol, you, history
    python mockroom/launch.py "?mode=coding"  # a round, preset
    python mockroom/launch.py --server        # only make sure the server is up (the login item runs this)

The server keeps running in the background after the window closes, so the Pair extension on LeetCode can reach it;
its output goes to data/server.log.
"""
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOM = Path(__file__).resolve().parent
ROOT = ROOM.parent
PORT = int(os.environ.get("MOCKROOM_PORT", "8765"))
BASE = f"http://127.0.0.1:{PORT}/"
WINDOWS = os.name == "nt"


def up():
    try:
        with urllib.request.urlopen(BASE, timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def start_server():
    """Start server.py detached from this process, so closing the window (or this launcher) doesn't stop it."""
    log = open(ROOT / "data" / "server.log", "a", encoding="utf-8")
    python = sys.executable
    kw = {}
    if WINDOWS:
        # pythonw has no console to flash, and the server must outlive the launcher.
        w = Path(python).with_name("pythonw.exe")
        python = str(w) if w.exists() else python
        kw["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        kw["start_new_session"] = True
    env = {**os.environ, "PYTHONUTF8": "1"}
    subprocess.Popen([python, "-X", "utf8", str(ROOM / "server.py")], cwd=ROOT, stdin=subprocess.DEVNULL,
                     stdout=log, stderr=log, env=env, **kw)
    for _ in range(100):  # the window should never land on a connection error
        if up():
            return True
        time.sleep(0.2)
    return False


def browser():
    """Chrome if it's here, else Edge (both have the speech recognition the room falls back to), else None."""
    if WINDOWS:
        roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        tails = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"]
        for tail in tails:
            for root in filter(None, roots):
                p = Path(root) / tail
                if p.exists():
                    return str(p)
        return None
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge", "Chromium"):
            p = Path("/Applications") / f"{app}.app" / "Contents" / "MacOS" / app
            if p.exists():
                return str(p)
        return None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def url_for(route):
    """A page from a route: `reps`, `#/reps`, `mockroom://reps` or `?mode=coding`. Anything odd opens home."""
    route = re.sub(r"^mockroom:/*", "", route or "").lstrip("/").removeprefix("#/").rstrip("/")
    if not route or not re.fullmatch(r"[A-Za-z0-9/_.?&=%+-]+", route):
        return BASE
    return BASE + route if route.startswith("?") else f"{BASE}#/{route}"


def open_window(url):
    b = browser()
    if b:
        subprocess.Popen([b, f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)


def main():
    args = sys.argv[1:]
    if not up() and not start_server():
        sys.exit(f"The Mock Room didn't start. Its log: {ROOT / 'data' / 'server.log'}")
    if "--server" not in args:
        open_window(url_for(next((a for a in args if not a.startswith("--")), "")))


if __name__ == "__main__":
    main()

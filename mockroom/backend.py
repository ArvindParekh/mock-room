"""The user's back-end code, running for real: Node 22 runs their TypeScript (type stripping), with Express 5 and SQLite.

A back-end round's server is their own file, started the way they'd start it at work and restarted whenever it
changes (like nodemon), so a crash, a stack trace or a slow query is the real thing. The room gives it three files
of its own (runtime/):
  db.ts              the database: SQLite in memory via node:sqlite, loaded from seed.sql on every start
  seed.sql           sample users, products and applications (the front-end round's fake API, as tables)
  room-preload.mjs   loaded first: whatever port their code listens on, it listens on the room's, on localhost only

Every request, theirs from the Requests panel, the preview's in a full-stack round, or the interviewer's, goes through
the room (request()), so each one is logged where the interviewer can read it. A Sandbox belongs to one round, or
to one practice or review run, and its working folder holds a copy of their files: the editor's files are never
touched by a restart.
"""
import collections
import http.client
import json
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import compat

ROOM = Path(__file__).resolve().parent
RUNTIME = ROOM / "backend"
NODE = os.environ.get("MOCKROOM_NODE") or shutil.which("node") or "node"
START_WAIT = 6.0        # seconds for a fresh server to start listening
REQUEST_TIMEOUT = 10.0  # a handler that never answers
MAX_BODY = 256 * 1024   # response bytes kept
LOG_LINES = 600
OUTPUT_CAP = 32 * 1024 * 1024  # bytes their server may write to disk (a print loop is stopped by the kernel)

STARTERS = {
    "server.ts": """// TypeScript on Node 22, with Express 5 and SQLite. The server restarts every time you save.
// The database starts fresh from the room's sample data on each start: users, products, applications
// (see db.ts for how to query it). Type-only imports need `import type`.
import express from "express";
import { db } from "./db.ts";

const app = express();
app.use(express.json());

app.get("/health", (req, res) => {
  res.json({ ok: true });
});

app.listen(3000, () => console.log("listening"));
""",
    "App.tsx": """// The front end. `fetch("/...")` and `api.get("/...")` go to your server.ts.
function App() {
  return (
    <div className="p-4">
      Hello
    </div>
  );
}
""",
}


def available():
    """Why back-end rounds can't run here, or "" when they can."""
    if not shutil.which(NODE) and not Path(NODE).exists():
        return "Node isn't installed, and back-end rounds run your server with it."
    if not (RUNTIME / "node_modules" / "express").exists():
        return "Express isn't installed for the room. Run the setup again, or `npm install` in mockroom/backend."
    return ""


def node_major():
    try:
        out = subprocess.run([NODE, "--version"], capture_output=True, text=True, timeout=10).stdout
        return int(out.strip().lstrip("v").split(".")[0])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0


# Node 22 needs the flag to run .ts files; from 23.6 type stripping is on by default, and newer Nodes may drop the flag.
STRIP_TYPES = ["--experimental-strip-types"] if node_major() < 23 else []


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Sandbox:
    def __init__(self, workdir, entry="server.ts"):
        self.dir = Path(workdir)
        self.entry = entry
        self.proc = None
        self.port = None
        self.files = {}          # what their server runs: {name: text}
        self.changed_at = 0.0
        self.running_files = None
        self.status = "stopped"  # stopped, starting, running, crashed, not_listening
        self.log = collections.deque(maxlen=LOG_LINES)
        self.log_n = 0           # lines ever logged, so a reader can ask for what's new
        self.exchanges = []      # every request and its response, in order
        self.lock = threading.RLock()
        self.start_lock = threading.Lock()
        self.last_used = time.time()

    # ---- logs ----
    def _log(self, text, stream="out"):
        with self.lock:
            self.log_n += 1
            self.log.append({"n": self.log_n, "stream": stream, "text": text[:2000], "t": time.time()})

    def log_since(self, n):
        with self.lock:
            return [line for line in self.log if line["n"] > n]

    def _pump(self, pipe, stream, proc):
        for raw in iter(pipe.readline, b""):
            text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            # Node's notice that type stripping and node:sqlite are experimental says nothing about their code.
            if "ExperimentalWarning" in text or "--trace-warnings" in text:
                continue
            self._log(text, stream)
        pipe.close()
        code = proc.wait()
        with self.lock:
            if proc is self.proc and self.status in ("running", "starting", "not_listening"):
                if code == 0:  # it ran to the end: nothing kept it alive
                    self.status = "not_listening"
                    self._log("[room] your server exited without listening. Does it call app.listen()?", "room")
                else:
                    self.status = "crashed"
                    self._log(f"[room] your server crashed (exit code {code})", "room")

    # ---- the process ----
    def sync(self, files):
        """The editor's latest files. The server restarts with them the next time it's needed."""
        with self.lock:
            files = {k: v for k, v in files.items() if isinstance(v, str)}
            if files != self.files:
                self.files, self.changed_at = files, time.time()
            self.last_used = time.time()

    def stale(self):
        return self.files != self.running_files or self.status in ("stopped",)

    def ensure(self, settle=0.0):
        """Start or restart the server if its code changed (or it isn't running). Returns the status.

        settle: restart only once the code has stopped changing for this long. The page's background sync passes
        one, so a server isn't restarted on every keystroke Neovim saves; a request doesn't, so it always runs
        the latest code."""
        # Its own lock, so two requests don't both restart it, and the log lock stays free while it starts.
        with self.start_lock:
            with self.lock:
                need = self.stale() and time.time() - self.changed_at >= settle
            if need:
                self.restart()
            return self.status

    def restart(self):
        with self.lock:
            self.stop(quiet=True)
            why = available()
            if why:
                self.status = "crashed"
                self._log("[room] " + why, "room")
                return
            self._prepare()
            self.port = free_port()
            env = compat.child_env({"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", ""),
                                    "ROOM_PORT": str(self.port), "NODE_ENV": "development", "FORCE_COLOR": "0",
                                    "NO_COLOR": "1"})
            cmd = [NODE, *STRIP_TYPES, "--disable-warning=ExperimentalWarning",
                   "--max-old-space-size=256", "--import", "./room-preload.mjs", self.entry]

            def limits():
                import resource
                resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_CAP, OUTPUT_CAP))

            self._log(f"[room] starting your server ({self.entry})", "room")
            self.proc = subprocess.Popen(cmd, cwd=self.dir, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                         stderr=subprocess.PIPE, **compat.sandbox(limits))
            self.running_files = dict(self.files)
            self.status = "starting"
            for pipe, stream in ((self.proc.stdout, "out"), (self.proc.stderr, "err")):
                threading.Thread(target=self._pump, args=(pipe, stream, self.proc), daemon=True).start()
            proc = self.proc
        # Wait outside the lock, so the log can fill while it starts.
        deadline = time.time() + START_WAIT
        while time.time() < deadline:
            if proc.poll() is not None:
                return  # crashed; _pump says so
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                    with self.lock:
                        if proc is self.proc:
                            self.status = "running"
                            self._log(f"[room] your server is up", "room")
                    return
            except OSError:
                time.sleep(0.05)
        with self.lock:
            if proc is self.proc and proc.poll() is None:
                self.status = "not_listening"
                self._log("[room] your server is running but isn't listening. Does it call app.listen()?", "room")

    def _prepare(self):
        """The working folder: their files, the room's runtime files, and Express."""
        self.dir.mkdir(parents=True, exist_ok=True)
        for name in ("db.ts", "seed.sql", "room-preload.mjs"):
            shutil.copyfile(RUNTIME / name, self.dir / name)
        (self.dir / "package.json").write_text('{"type": "module"}\n')
        link = self.dir / "node_modules"
        if not link.exists():
            compat.link_dir(link, RUNTIME / "node_modules")
        for name, text in self.files.items():
            if name not in ("db.ts", "seed.sql", "room-preload.mjs", "package.json") and "/" not in name:
                (self.dir / name).write_text(text)

    def stop(self, quiet=False):
        with self.lock:
            proc, self.proc = self.proc, None
            if proc and proc.poll() is None:
                compat.kill_tree(proc)
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    pass
                if not quiet:
                    self._log("[room] server stopped", "room")
            self.status = "stopped"
            self.running_files = None
            if compat.WINDOWS:
                # Take the node_modules junction away while nothing runs, so a cleanup of this folder (a temporary
                # one, say) can never reach through it into the room's own node_modules.
                try:
                    os.rmdir(self.dir / "node_modules")
                except OSError:
                    pass

    # ---- requests ----
    def request(self, method, path, headers=None, body=None, who="you"):
        """Send one request to their server (restarting it first if their code changed). Returns the exchange."""
        method = str(method or "GET").upper()
        if method not in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"):
            method = "GET"
        path = str(path or "/").strip() or "/"
        if not path.startswith("/"):
            path = "/" + path
        headers = {str(k): str(v) for k, v in (headers or {}).items() if str(k).strip()}
        data = None
        if body not in (None, ""):
            data = body if isinstance(body, str) else json.dumps(body)
            if not any(k.lower() == "content-type" for k in headers):
                headers["Content-Type"] = "application/json"
        self.last_used = time.time()
        status = self.ensure()
        ex = {"who": who, "method": method, "path": path, "headers": headers, "body": data or "", "at": time.time()}
        if status != "running":
            ex.update(status=0, error={"crashed": "Your server isn't running: it crashed. The log says why.",
                                       "not_listening": "Your server never started listening (app.listen).",
                                       }.get(status, "Your server isn't running."), ms=0, response="", resp_headers={})
            return self._keep(ex)
        t0 = time.time()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=REQUEST_TIMEOUT)
            conn.request(method, path, body=data.encode() if data else None, headers=headers)
            r = conn.getresponse()
            raw = r.read(MAX_BODY + 1)
            ex.update(status=r.status, resp_headers={k.lower(): v for k, v in r.getheaders()
                                                     if k.lower() in ("content-type", "location", "retry-after",
                                                                      "etag", "cache-control", "x-request-id")},
                      response=raw[:MAX_BODY].decode("utf-8", errors="replace"), truncated=len(raw) > MAX_BODY)
            conn.close()
        except socket.timeout:
            ex.update(status=0, error=f"No response in {REQUEST_TIMEOUT:.0f} seconds: a handler that never calls "
                                      "res.json(), res.send() or res.end()?", response="", resp_headers={})
        except OSError as e:
            ex.update(status=0, error=f"The request didn't go through ({e}).", response="", resp_headers={})
        ex["ms"] = round((time.time() - t0) * 1000)
        return self._keep(ex)

    def _keep(self, ex):
        with self.lock:
            ex["n"] = len(self.exchanges) + 1
            self.exchanges.append(ex)
            del self.exchanges[:-200]
        return ex

    def exchanges_since(self, n):
        with self.lock:
            return [e for e in self.exchanges if e["n"] > n]

    def state(self, log_since=0, ex_since=0):
        with self.lock:
            return {"status": self.status, "stale": self.files != self.running_files and self.status != "stopped",
                    "log": self.log_since(log_since), "exchanges": self.exchanges_since(ex_since)}


def summary(ex, limit=700):
    """One exchange as the interviewer reads it."""
    who = "You (the interviewer) sent" if ex["who"] == "interviewer" else "The candidate sent"
    line = f"{who} {ex['method']} {ex['path']}"
    if ex.get("body"):
        line += f" with body {ex['body'][:300]}"
    if ex.get("error"):
        return line + f" -> no response: {ex['error']}"
    body = ex.get("response") or ""
    return line + f" -> {ex['status']} ({ex['ms']} ms) {body[:limit]}{'…' if len(body) > limit else ''}"


# Sandboxes that aren't tied to a round (practice, the review's Run it), by key, closed when idle.
_loose = {}
_loose_lock = threading.Lock()
LOOSE_IDLE = 20 * 60
LOOSE_MAX = 3


def loose(key, workdir_factory, entry="server.ts"):
    with _loose_lock:
        sb = _loose.get(key)
        if sb is None:
            if len(_loose) >= LOOSE_MAX:
                oldest = min(_loose, key=lambda k: _loose[k].last_used)
                _loose.pop(oldest).stop(quiet=True)
            sb = _loose[key] = Sandbox(workdir_factory(), entry)
        return sb


def reap():
    with _loose_lock:
        for k, sb in list(_loose.items()):
            if time.time() - sb.last_used > LOOSE_IDLE:
                _loose.pop(k).stop(quiet=True)


def close_all():
    with _loose_lock:
        for sb in _loose.values():
            sb.stop(quiet=True)
        _loose.clear()

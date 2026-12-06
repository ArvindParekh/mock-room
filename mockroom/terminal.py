"""The user's real Neovim inside the Mock Room page: nvim runs in a pseudo-terminal here, and the page shows it with
xterm.js. Output streams to the page over the same fetch-streaming the interviewer turns use, and keystrokes come
back as small POSTs, which on localhost is fast enough to feel native and needs no WebSocket code.
"""
import fcntl
import os
import pty
import signal
import struct
import termios
import threading
import time

NVIM_RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nvim", "mock.lua")


def clamp(cols, rows):
    return max(20, min(500, int(cols))), max(5, min(200, int(rows)))


class Terminal:
    def __init__(self, path, cols, rows, more=()):
        self.path = path
        cols, rows = clamp(cols, rows)  # validate before forking, so a bad size can't strand a child
        env = {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor"}
        # More files (a full-stack round's App.tsx) open as further buffers; the first one is on screen.
        cmd = ["nvim", "--cmd", f"luafile {NVIM_RULES}", str(path), *map(str, more)]
        # pty.fork gives the child a controlling terminal, which nvim's job control and resize handling expect.
        # The child only execs, so forking from a threaded server is safe here.
        pid, fd = pty.fork()
        if pid == 0:
            # In the child, nothing may return into the server's code (it would answer HTTP requests from a copy of
            # the server): exec, or exit.
            try:
                os.chdir(os.path.dirname(str(path)))
                os.execvpe(cmd[0], cmd, env)
            finally:
                os._exit(127)
        self.pid, self.fd = pid, fd
        self.alive = True
        # Guards the fd number: write and resize hold it, and the pump takes it before closing the fd, so a
        # keystroke can never go to a number the kernel has already handed to something else.
        self.fd_lock = threading.Lock()
        self.resize(cols, rows)
        # Output so far, so a reloaded page can replay the screen. Indices are absolute: chunk i is chunks[i - base],
        # and trimming the front raises base, so a reader's position stays valid.
        self.chunks, self.base = [], 0
        self.cond = threading.Condition()
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        while True:
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                data = b""
            with self.cond:
                if not data:
                    # Only this thread reads the fd, so only it closes it: closing it from close() while a read
                    # is pending could hand the number to a new socket and steal its bytes.
                    with self.fd_lock:
                        self.alive = False
                        try:
                            os.close(self.fd)
                        except OSError:
                            pass
                    self.cond.notify_all()
                    return
                self.chunks.append(data)
                if len(self.chunks) > 4000:  # keep the replay buffer bounded
                    self.base += len(self.chunks) - 2000
                    self.chunks = self.chunks[-2000:]
                self.cond.notify_all()

    def read_from(self, index, timeout=15):
        """Output after absolute position `index`, waiting up to `timeout` for some. Returns (chunks, next, alive).

        A reader older than the replay buffer (a page reloaded long into the round) gets what's kept, and nvim is
        asked to redraw the whole screen, since the kept tail alone can't rebuild it.
        """
        with self.cond:
            end = self.base + len(self.chunks)
            if index >= end and self.alive:
                self.cond.wait(timeout)
                end = self.base + len(self.chunks)
            stale = index < self.base
            start = max(index, self.base) - self.base
            out = self.chunks[start:]
            alive = self.alive
        if stale and alive:
            self.redraw()
        return out, end, alive

    def redraw(self):
        # A size change makes nvim repaint everything (Ctrl-L is a window motion in many Neovim configs, so it can't be used).
        with self.fd_lock:
            if not self.alive:
                return
            try:
                fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", max(5, self.rows - 1), self.cols, 0, 0))
                fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.rows, self.cols, 0, 0))
            except OSError:
                pass

    def write(self, data):
        with self.fd_lock:
            if self.alive:
                try:
                    os.write(self.fd, data)
                except OSError:
                    pass  # nvim just exited

    def resize(self, cols, rows):
        self.cols, self.rows = clamp(cols, rows)
        with self.fd_lock:
            if self.alive:
                try:
                    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.rows, self.cols, 0, 0))
                except OSError:
                    pass

    def close(self):
        if not self.alive and self.pid is None:
            return
        try:
            os.kill(self.pid, signal.SIGTERM)
            for _ in range(20):
                if os.waitpid(self.pid, os.WNOHANG)[0]:
                    break
                time.sleep(0.05)
            else:
                os.kill(self.pid, signal.SIGKILL)
                os.waitpid(self.pid, 0)
        except (ProcessLookupError, ChildProcessError):
            pass
        self.pid = None  # the pump thread sees the pty close and closes the fd itself

"""Portable launch helpers. All executables are built from adjacent source."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager


_workers = []


def register(proc):
    """Keep a response-per-query worker for an explicit final consistency check."""
    if proc.stdin is None or proc.stdout is None or proc in _workers:
        raise ValueError("Expected a new worker with two pipes")
    _workers.append(proc)


def finish():
    """Call in the main program. Errors during atexit can be ignored by Python."""
    while _workers:
        proc = _workers.pop()
        proc.stdin.close()
        extra = proc.stdout.read()
        proc.stdout.close()
        if proc.wait() != 0 or extra:
            raise RuntimeError(f"Worker {proc.args} failed or left an unread reply")


def execute(*args):
    subprocess.run(list(map(str, args)), check=True)


def python(path, *args):
    execute(sys.executable, "-B", "-S", Path(path).resolve(), *args)


@contextmanager
def rust(source, **constants):
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / ("verify.exe" if os.name == "nt" else "verify")
        env = dict(os.environ, **{k: str(v) for k, v in constants.items()})
        subprocess.run(["rustc", "--edition=2021", "-O", "-C", "overflow-checks=yes",
                        "-C", "codegen-units=1", str(Path(source).resolve()), "-o", str(out)],
                       env=env, check=True)
        yield out

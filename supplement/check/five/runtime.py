"""Persistent local Rust workers shared between successive checks."""
import atexit
from functools import cache
from pathlib import Path
import subprocess
from common import launch


@cache
def worker(name):
    program = launch.rust(Path(__file__).with_name(name + ".rs"))
    path = program.__enter__()
    proc = subprocess.Popen([path], text=True, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)

    launch.register(proc)

    @atexit.register
    def cleanup():
        try:
            if proc.returncode is None:
                proc.communicate()
        finally:
            program.__exit__(None, None, None)

    return proc

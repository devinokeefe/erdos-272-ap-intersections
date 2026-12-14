"""Compile the small checked-in Rust calculators on first use."""
import atexit
from functools import lru_cache
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from common import launch

if not __debug__:
    raise RuntimeError("Integer checks require assertions")


@lru_cache(None)
def worker(stem):
    assert stem in ("centers", "corners", "pivot", "root", "sites", "vacant")
    folder = TemporaryDirectory()
    exe = Path(folder.name) / (stem + (".exe" if os.name == "nt" else ""))
    source = Path(__file__).resolve().with_name(stem + ".rs")
    subprocess.run(["rustc", "--edition=2021", "-O", "-C", "overflow-checks=yes",
                    str(source), "-o", str(exe)], check=True, cwd=folder.name)
    child = subprocess.Popen([str(exe)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True)
    launch.register(child)

    @atexit.register
    def finish():
        try:
            if child.returncode is None:
                child.stdin.close()
                child.stdout.read()
                child.wait()
                child.stdout.close()
        finally:
            folder.cleanup()

    return child

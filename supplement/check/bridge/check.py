"""Checks based only on the order and shortest omitter bins."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from launch import rust, execute

if __name__ == "__main__":
    with rust(here / "check.rs") as binary:
        execute(binary)

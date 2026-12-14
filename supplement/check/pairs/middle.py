"""Checks for the empty and two-point intersections at orders at least 28."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from launch import execute, python, rust

if __name__ == "__main__":
    python(here / "long.py")
    for case in ["empty", "direct", "both"]:
        with rust(here / (case + ".rs")) as exe:
            execute(exe)
    print("PASS middle pairs")

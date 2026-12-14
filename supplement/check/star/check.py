"""Exact comparison for the unrestricted star lemma."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from launch import python

if __name__ == "__main__":
    for file in ["angles.py","scale.py","finite.py"]:
        python(here / file)
    print("PASS unrestricted star")

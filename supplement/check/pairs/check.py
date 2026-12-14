"""Transversal pairs at every order from 13, in three parts."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from launch import python

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for stage in ("early", "middle", "one"):
        python(here / (stage + ".py"))
    print("PASS transversal pairs", flush=True)

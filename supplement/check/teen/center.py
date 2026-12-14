"""Every type of minimal collection of triples with empty intersection."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from launch import execute, rust


if __name__ == "__main__":
    for n in range(13, 28):
        with rust(HERE / "center.rs", BOARD_N=n) as exe:
            execute(exe)
            if n <= 19:
                execute(exe, "tetra")
    print("PASS centering", flush=True)

"""Orders 13..19 after the pair case and the shared triple test for 20..27."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from launch import python


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    python(HERE / "example.py")
    python(HERE / "center.py")
    python(HERE / "charts.py", "BDGM", *range(13, 20))
    python(HERE / "charts.py", "L", 13, 14)
    python(HERE / "charts.py", "QW", *range(15, 20))
    for n in range(15, 20):
        python(HERE / "twins.py", n)
    print("PASS teen", flush=True)

"""The one-common-site comparison with an actual pair. No input files."""
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from common import grids
from common.launch import rust
from star.thresholds import threshold


def panel(n):
    stop = threshold(n)
    support = [0] + [grids.support(n, g, 1) for g in range(1, n)]
    saving = [0]*4
    for s in range(4, stop):
        extra = max(grids.correction(n, g, 1, s-3) for g in range(1, n))
        saving.append(max(0, s-3-extra))
    assert len(support) == n and len(saving) == stop
    return [n, stop, *support, *saving]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    inputs = "\n".join(" ".join(map(str, panel(n))) for n in range(28, 52))
    with rust(here / "one.rs") as exe:
        subprocess.run([str(exe)], input=inputs, text=True, check=True)

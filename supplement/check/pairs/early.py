"""The actual-pair proof on orders 13 through 27."""

from pathlib import Path
from subprocess import PIPE, Popen, run
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from launch import execute, rust


def common_pair(both, graph):
    """Every retained row meets the pair and each triple contains x."""
    data = run([both, "short"], stdout=PIPE, text=True, check=True)
    floors = {}
    n = 13
    with Popen([graph], text=True, stdin=PIPE, stdout=PIPE) as proc:
        for line in data.stdout.splitlines():
            key, *v = line.split()
            if key == "rank":
                order, x, gap, w, p, low = map(int, v)
                assert order == n and 0 <= x < x+gap < n and 0 <= w <= gap
                assert low >= p >= 0
                at = x, gap, w, n == 13 and p < 13
                val = p, low-p, low
                old = floors.get(at, val)
                floors[at] = tuple(map(min, val, old))
                continue
            assert key == "end" and v == [str(n)] and n <= 27
            need = 1 + n*(n-1)//2 + (n-1)//4
            high = 0
            for (x, gap, w, _), (p, g, t) in sorted(floors.items()):
                def score(z):
                    pair = (1 << x) | (1 << (x+gap))
                    print(n, 3, x+w, z, 4, 1 << x, t, p, g, 3, 1, 200000, 0,
                          pair, file=proc.stdin, flush=True)
                    ok, count, *hist = map(int, proc.stdout.readline().split())
                    assert ok in (0, 1) and len(hist) % 2 == 0
                    assert sum(hist[1::2]) == count
                    return count if ok else need

                val = score(6)
                if val >= need:
                    val = max(score(z) for z in range(6))
                assert val < need, (n, x, gap, w, p, g, t, val)
                high = max(high, val)
            print("Both endpoints", n, "tests", len(floors), "largest", high, flush=True)
            floors.clear()
            n += 1
        assert n == 28 and not floors
        proc.stdin.close()
        assert not proc.stdout.read() and not proc.wait()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for source in ["star.rs", "two.rs"]:
        with rust(HERE / source) as exe:
            for n in range(13, 28):
                execute(exe, n)
    with rust(HERE / "both.rs") as both, rust(HERE.parent / "four" / "graph.rs") as graph:
        common_pair(both, graph)
    print("PASS early pairs", flush=True)

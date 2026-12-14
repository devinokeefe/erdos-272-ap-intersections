"""Quartets sharing a pair, counting the remaining rows of size at least five.

For T the family admits a prescribed legal triple. For D only the
quartet condition is given. F indicates a common triple in the
quartets (the prescribed one in TF). The other cases have suffix N.
"""
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Enable assertions")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import launch
from four import meter, placements


def extra(graph, n, c, z, q, cells):
    """The graph bound at simultaneous floors applies to all cells.
    Subdivide until it suffices throughout, or fail on a singleton.
    """
    if not cells:
        return
    t, p, g, limit = map(min, zip(*cells))
    j = graph.common_triple(n, c, z, t, p, g, q)
    if j <= limit:
        return
    assert len(cells) > 1, (n, c, z, q, t, p, g, limit, j)
    k = len(cells)//2
    extra(graph, n, c, z, q, cells[:k])
    extra(graph, n, c, z, q, cells[k:])


def test(graph, n, case):
    assert case in ('TN', 'TF', 'DN', 'DF')
    q = {'DF': 5, 'TF': 15}.get(case)
    jobs = []
    for s in ([5] if case[0] == 'D' else range(5, 9)):
        jobs.append((s, placements.band(meter.grid(n, case, s, 6))))
    deferred = 0
    for c in range((n-1)//2, -1, -1):
        for z in range(6):
            board = placements.Placement(graph, n, 5, c, z)
            pending = []
            for s, rows in jobs:
                board.close(case, s, rows, defer=pending.append if q else None)
            if pending:
                deferred += len(pending)
                print("fixed", n, case, c, z, len(pending), flush=True)
                extra(graph, n, c, z, q, sorted(pending))
    a = graph.ask.cache_info()
    b = graph.common_triple.cache_info()
    print("Pair extensions", n, case, len(jobs), a.misses, deferred, b.misses, flush=True)
    graph.ask.cache_clear()
    graph.common_triple.cache_clear()


def run():
    with launch.rust(HERE.parent / "four" / "graph.rs") as exe:
        graph = placements.Graph(exe)
        try:
            for n in range(25, 28):
                for case in ('TN', 'TF'):
                    test(graph, n, case)
            for case in ('DN', 'DF'):
                test(graph, 27, case)
        finally:
            graph.close()
    launch.finish()


if __name__ == '__main__':
    run()

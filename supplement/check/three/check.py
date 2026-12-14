"""Verification for the section on families containing a triple."""
from math import comb, isqrt
from pathlib import Path
from subprocess import PIPE, Popen, run
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from common import grids, launch
from three import ranges, prefix, positions
from star.thresholds import threshold


LAST = tuple(threshold(n) - 1 for n in range(28, 240))


def bound(n):
    return 1 + n * (n - 1) // 2 + (n - 1) // 4


def stock(n, k):
    return sum(min(j, n - j + 1) for j in range(k, n + 1))


def discount(b, f):
    """Least v >= 0 with (v+2)^2 + 4(b-1) >= 4f."""
    return max(0, isqrt(max(0, 4 * (f - b + 1) - 1)) - 1)


def compiler(folder, name, source=ROOT):
    exe = Path(folder, name + (".exe" if sys.platform == "win32" else ""))
    run(["rustc", "--edition=2021", "-O", "-C", "codegen-units=1",
         "-C", "overflow-checks=yes", source / (name + ".rs"), "-o", exe],
        check=True)
    return exe


def empty(folder):
    """No common site. The finite interval count (T2) and the placement test."""
    margins = []
    for n in range(74, 1000):
        total = sum(stock(1 + (n - 1) // d, 4)
                    for d in range(1, 1 + (n - 1) // 3))
        total += 7 * n - 4 - discount(7, stock(n, 4))
        margins.append((bound(n) - total, n))
    assert min(margins) == (29, 74)
    run([compiler(folder, "empty"), *map(str, range(28, 74))], check=True)


def verify_prices():
    """The numbers in bft(), pairb(), grids() and the small support cap."""
    for n in range(13, 65):
        lim = n-3 if n < 28 else LAST[n - 28]
        for s in range(4, lim + 1):
            cap = 4 if n >= 37 else 1 if s < 8 else 2 if s < 14 else 3
            for d in range(1, n):
                price = grids.correction(n, d, 1, S=s - 3)
                assert price <= cap
                if n <= 36 and s < 16:
                    assert price <= {6: 2, 10: 2, 12: 3}.get(d, 0)
                if n <= 39:
                    assert grids.support(n, d, 1) <= 4

    # Weighted room, q=2. The maximum is nondecreasing in the order.
    fees = {6: 3, 10: 1, 12: 3, 18: 3, 20: 1, 24: 3, 30: 7, 36: 1, 42: 1}
    for d in range(1, 96):
        for D in grids.ideals(d):
            room = [min(4, 2 * ((95 - d) * u // d)) for u in D]
            cover = min(sum(a * b for a, b in zip(c, room))
                        for c in grids.coefficients(D))
            loss = sum(grids.totient(b) for b in D[1:])
            assert 2 * len(grids.boundary(D)) + cover - loss <= fees.get(d, 0)


def book_limit(n):
    return 5 if n <= 22 else 8 if n <= 24 else 9


def short_ranks(solver, lines):
    """Each rank request carries simultaneous floors on f, o and g.
    A successful answer colors every possible retained member, including
    genuine members. All arithmetic uses physical positions 0, ..., n-1.
    """
    n = 13
    count = phased = calls = guarded = 0
    for line in lines:
        key, *v = line.split()
        if key == "end":
            order, one, several = map(int, v)
            assert order == n
            print('Order', n, 'extent tests', one, several,
                  'mixed ranks', count, 'phased', phased, 'calls', calls,
                  'requiring x', guarded, flush=True)
            n += 1
            count = phased = calls = guarded = 0
            continue
        assert key == "rank"
        order, s, l, w, u, r, o, f, g = map(int, v)
        assert n == order and 13 <= n <= 27 and 0 <= l <= l+w < n
        assert 4 <= s <= n-3
        assert u == int(n < 20)
        if u:
            assert r == 2
        assert r in (2, 3) or (r == 4 and n >= 24 and s >= 5)
        assert min(o, f, g) >= 0
        count += 1
        k = 4 if r == 4 else 3
        # The Rust test requests a coloring for u=1 only below 20.
        # No u=0 case is run below 20.
        need = bound(n) + 1 - u - (s if k == 4 else 0)
        b = max(0, s-3 - (1 if s < 8 else 2 if s < 14 else 3))
        V = s*(n-2) - comb(s, 2) - max(0, discount(2, f)-1)
        room = (r-1)*((b+2)**2//4)
        Y = r*(n-3-b) - 2*(r-2) - max(0, discount(1, o-room)-b)
        t = max(f+o+g, need-V-Y)

        def color(z, guard):
            nonlocal calls
            calls += 1
            print(n, k, l+w, z, s, 1 << l, t, f+o, g, k, 1, 200000, 0, guard,
                  file=solver.stdin, flush=True)
            ok, total, *hist = map(int, solver.stdout.readline().split())
            assert ok in (0, 1) and len(hist) % 2 == 0
            assert sum(hist[1::2]) == total
            return total if ok else need

        def test(guard):
            nonlocal phased
            if color(6, guard) < need:
                return True
            phased += 1
            return all(color(z, guard) < need for z in range(6))

        if not test(0):
            assert u == 1
            guarded += 1
            for x in range(n):
                if x != l and max(l, x) >= l+w:
                    assert test((1 << l) | (1 << x)), (line, need, t, x)
    assert n == 28 and not count


def short_books(graph):
    """All triples on a common pair. Two choices of retained minimum."""
    from four import meter, placements
    for n in range(20, 28):
        for tag, k in (('M', 4), ('Y', 5)):
            jobs = [(s, placements.band(meter.grid(n, tag, s, 6)))
                    for s in range(k, book_limit(n)+1)]
            for c in range((n-1)//2, -1, -1):
                work = jobs
                for z in (6, 0, 1, 2, 3, 4, 5):
                    if not work:
                        break
                    board = placements.Placement(graph, n, k, c, z)
                    split = []
                    for s, rows in work:
                        try:
                            board.close(tag, s, rows)
                        except placements.Unresolved:
                            if z != 6:
                                raise
                            split.append((s, rows))
                    if z == 6:
                        work = split
            graph.ask.cache_clear()
        print('Common pair', n, 'passed', flush=True)


def short_links(exe, path):
    from four import placements
    lines = run([exe, "short"], check=True, text=True, stdout=PIPE)
    with Popen([path], text=True, stdin=PIPE, stdout=PIPE) as proc:
        short_ranks(proc, lines.stdout.splitlines())
        proc.stdin.close()
        assert not proc.stdout.read()
        assert not proc.wait()
    graph = placements.Graph(path)
    try:
        short_books(graph)
    finally:
        graph.close()


def links(folder, graph):
    """One common site including the large orders."""
    assert len(LAST) == 239 - 28 + 1
    verify_prices()
    exe = compiler(folder, "links")
    short_links(exe, graph)
    run([exe, *map(str, LAST)], check=True)


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    with TemporaryDirectory() as folder:
        empty(folder)
        graph = compiler(folder, 'graph', ROOT.parent / 'four')
        links(folder, graph)
        ranges.check()
        prefix.check()
        positions.check(compiler(folder, 'positions'), graph)
    launch.finish()
    print("PASS triples")


if __name__ == "__main__":
    main()

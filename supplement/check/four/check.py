"""Integer verification for minimum four on orders 28 to 79 and auxiliary bounds at 24 to 27."""
import argparse
from math import comb
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

if not __debug__:
    raise RuntimeError("Enable assertions")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from common import launch
from four import contacts, meter, placements, quartets, tariff, tiny


def compile_checker(directory, stem):
    source = HERE / (stem + '.rs')
    exe = Path(directory) / (stem + ('.exe' if os.name == 'nt' else ''))
    subprocess.run(['rustc', '--edition=2021', '-O', '-C', 'overflow-checks=yes',
                    '-C', 'target-cpu=native', str(source), '-o', str(exe)],
                   check=True, cwd=directory)
    return exe


def short():
    """The price and gain from Lemma five:six, independently checked in five."""
    margins = []
    for n, gain in enumerate((1381, 1558, 1698, 1896, 1640, 1793, 1756,
                              2273, 2208, 2151), 28):
        t = 14 if n <= 34 else 15
        D = comb(n, 3) - (n-1)**2//4
        spare = t*contacts.target(n) - D - gain
        margins.append(spare - (t-2)*(n+3) - 32)
        assert margins[-1] > 0
        if n in (28, 29, 30, 31, 32):
            # At n=31 only the case of five extensions is dropped.
            L = 1 if n == 31 else n-3
            assert spare > 5*(t-2)+4+(t-4)*(n-4+L)+4*14
    print('Short margins', *margins, flush=True)


# Try the full graph above these thresholds. The calculation requires
# a successful coloring before shortening any interval of totals.
HIGH = (138, 150, 163, 174, 185, 205, 224, 246, 266, 287, 309, 332, 355)


def order(n, m, graph, counter, verbose, transversal=False, pair=False):
    jobs = []
    seen = []
    boxes = 0
    if pair:
        assert n == 27 and m == 5
        branch = [('D', 5)] + [('T', s) for s in range(5, 9)]
    elif n <= 27 and not transversal:
        assert 24 <= n <= 27
        kinds = "AUV" if n <= 26 else "AUVBN"
        branch = ((a, 4 if a in "AB" else 5) for a in kinds)
    elif n <= 27:
        assert m == 4
        branch = (('L', s) for s in range(4, 8 + int(n > 24)))
    else:
        branch = meter.cases(n)
    for case, s in branch:
        if contacts.minimum(case) != m:
            continue
        seen.append((n, m, case, s))
        work = meter.grid(n, case, s, 6)
        if work and case == 'V' and n >= 37:
            work = quartets.trim(counter, n, s, work)
        if work:
            jobs.append((case, s, placements.band(work), (1 << n)-1))
            boxes += len(work)
    start = graph.ask.cache_info().misses
    largest = 0
    if jobs:
        for c in range((n-1)//2, -1, -1):
            lower = n <= 27 and not transversal and not pair

            def attempt(z, work, restart=False):
                nonlocal largest
                missed = []
                board = placements.Placement(graph, n, m, c, z)
                cutoff = None
                if m == 4 and n-24 < len(HIGH) and (z < 6 or lower):
                    t0 = HIGH[n-24]
                    limit = 200000 if n <= 27 else 1000000
                    required = contacts.goal(n, 'L' if transversal else 'A')
                    for t in range(t0, t0+(25 if transversal else 1), 6):
                        color = board.price(t, 0, 0, 4, 0, 4, 1, limit=limit)
                        if color < required:
                            largest = max(largest, color)
                            cutoff = t
                            break
                for case, s, rows, sites in work:
                    # For a single h the short-row restrictions are strongest.
                    # Keep only the h values still needing the six congruences.
                    separate = lower and s > m
                    if not restart and m == 4 and n <= 50:
                        separate |= s >= 6 or (transversal and s >= 5)
                    todo = 0
                    while sites:
                        chosen = sites & -sites if separate else sites
                        sites ^= chosen
                        try:
                            board.close(case, s, rows, cutoff, allowed=chosen)
                        except placements.Unresolved:
                            if z != 6:
                                raise
                            todo |= chosen
                    if todo:
                        missed.append((case, s, rows, todo))
                return missed

            use_first = (lower and n >= 26) or (m == 4 and not lower and n <= 50)
            remain = attempt(6, jobs) if use_first else jobs
            if remain:
                for z in range(6):
                    try:
                        attempt(z, remain)
                    except placements.Unresolved:
                        # A smaller list need not reduce greedy color count.
                        # Start from the full list of positions and jobs,
                        # with a fresh table of previously obtained bounds.
                        attempt(z, jobs, restart=True)
            if verbose:
                used = graph.ask.cache_info().misses-start
                print('pivot', n, m, c, used, flush=True)
    calls = graph.ask.cache_info().misses-start
    print('Pair' if pair else 'Transversal' if transversal else 'Passed', n, m, len(seen), len(jobs), boxes, calls, largest, flush=True)
    graph.ask.cache_clear()
    return seen


def coverage(n):
    """Read back the mathematical ranges, separately from meter.cases."""
    if n < 28:
        for s in range(4, 8 if n == 24 else 9):
            yield n, 4, 'L', s
        yield n, 4, 'A', 4
        yield n, 4, 'U', 5
        yield n, 4, 'V', 5
        if n == 27:
            yield n, 5, 'B', 4
            yield n, 5, 'N', 5
            yield n, 5, 'D', 5
            for s in range(5, 9):
                yield n, 5, 'T', s
        return
    assert 28 <= n <= 79
    limit = next(t for b, t in ((30, 9), (60, 13), (70, 14), (79, 15)) if n <= b)
    yield n, 4, 'A', 4
    yield n, 5, 'B', 4
    for s in range(5, limit+1):
        for case in 'UV':
            yield n, 4, case, s
        for case in 'ND' + ('F' if n >= 37 else ''):
            yield n, 5, case, s
        if n >= 38 and s >= 6:
            for case in 'SK':
                yield n, 6, case, s


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('orders', type=int, nargs='*',
                        help='optional subset of orders, default 24 through 79')
    parser.add_argument('--retained', type=int, choices=(4, 5, 6),
                        help='optional subset by retained minimum')
    parser.add_argument('--tariff-only', action='store_true')
    parser.add_argument('--short-transversal', action='store_true',
                        help='only the additional three-site member tests on 24 through 27')
    parser.add_argument('--lower', action='store_true',
                        help='only the additional minimum-four cases at 24 to 27')
    parser.add_argument('--verbose', action='store_true')
    args = parser.parse_args()
    if sum(map(bool, (args.short_transversal, args.lower,
                      args.retained, args.tariff_only))) > 1:
        parser.error('Please choose a single stage')
    first = 28 if args.retained else 24
    last = 27 if args.short_transversal or args.lower else 79
    orders = args.orders or range(first, last+1)
    sizes = (args.retained,) if args.retained else (4, 5, 6)
    assert all(first <= n <= last for n in orders)
    with TemporaryDirectory() as tmp:
        tariff.check(compile_checker(tmp, 'tariff'))
        if args.tariff_only:
            launch.finish()
            return
        short()
        contacts.small_prices()
        tiny.check()
        exe = compile_checker(tmp, 'graph')
        quad = compile_checker(tmp, 'quad')
        graph = placements.Graph(exe)
        counter = quartets.Counter(quad)
        tested = []
        try:
            print('Columns: n k cases graph_cases boxes calls max_initial_colors',
                  flush=True)
            for n in orders:
                if n <= 27:
                    if not args.lower:
                        tested += order(n, 4, graph, counter, args.verbose, transversal=True)
                    if not args.short_transversal:
                        for m in (4, 5):
                            tested += order(n, m, graph, counter, args.verbose)
                        if n == 27:
                            tested += order(n, 5, graph, counter, args.verbose, pair=True)
                    continue
                for m in sizes:
                    tested += order(n, m, graph, counter, args.verbose)
        finally:
            graph.close()
            counter.close()
    launch.finish()
    actual = sorted(tested)
    expected = sorted((n, k, case, s) for n in orders for _, k, case, s in coverage(n)
                      if k in sizes and (not args.short_transversal or case == 'L')
                      and (not args.lower or case != 'L'))
    assert actual == expected
    count = len(actual)
    if not args.orders and not args.retained and not args.short_transversal and not args.lower:
        assert count == len(set(actual)) == 3221
        assert sum(n < 28 and case == 'L' for n, _, case, _ in actual) == 19
        assert sum(n < 28 and case != 'L' for n, _, case, _ in actual) == 19
        counts = [sum(n >= 28 and k == m for n, k, _, _ in actual) for m in sizes]
        assert counts == [1020, 1435, 728]
        print('Full minimum-four verification passed, cases', count)
    else:
        print('Selected cases verified', count)


if __name__ == '__main__':
    run()

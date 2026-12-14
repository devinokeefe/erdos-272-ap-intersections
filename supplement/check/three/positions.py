"""Two thresholds with a specified first common point and an integer pivot.

Kinds 0,2,3 have a sole triple, respectively r=4, a short row missing
one of the three, or all short rows containing all three. Kind 1 has
several triples. Only the last three modes are used at r>=5.
"""
from functools import cache
from itertools import accumulate
from subprocess import PIPE, Popen

from common import blocks, grids, root
from five import native
from large import labels, pivot
from large import profiles as pr
from six import bands
from three import ranges


def six(n, r, s, mode):
    """The cost of the individual contact assignments on sizes >=6."""
    assert 37 <= n <= 53
    assert (r, s) in ((6, 6), (6, 7), (6, 8), (7, 7))

    def contacts(case, p):
        j = r-1+int(mode != 3 and r == s)
        a = (r-1 if mode == 3 else r-3 if mode == 2 else 1)
        return native.cost(n, 6, 2, p, ((6, s), (s, j), (s, a)))

    outside = {1: n+6, 2: n+4, 3: n-1}[mode]
    case = bands.Case(n, 6, 3, r, s, outside, method=contacts, common=s, pair=r)
    for effort in (2, 3):
        if not bands.sweep(case, width=64, minimum=1, effort=effort):
            return
    raise AssertionError((n, r, s, mode))


def first_remaining(n, several):
    """All ordinary counts above the returned ceiling are excluded.

    Bins skipped on a failed test will be covered in their entirety
    by the position calculation. The bin size is only a search choice.
    """
    upper = pr.stock(n, 4)
    target = ranges.bound(n)-(n-1 if several else 1)
    p = upper*min(93, 60+n//4+int(several)*4)//100
    first = p
    while p <= upper:
        q = target-pivot.cap(n, p, stride=max(1, n//6))
        if q < p:
            p += max(1, upper//100)
            first = p
        else:
            p = q+1
    return min(first-1, upper)


@cache
def premiums(n):
    costs = [max(grids.correction(n, d, 2), grids.support(n, d, 2)-d+1)
             for arm in (n-1, (n-1)//2) for d in range(1, arm+1)]
    return list(accumulate(sorted(costs, reverse=True), initial=0))


@cache
def common(n, r):
    return max(sum(max(i-2*j, 0) for i in range(4, r)
                   for j in grids.divisors(d)) for d in range(1, 1+(n-1)//2))


@cache
def constants(n, r, s, mode):
    j = r-1+int(mode in (1, 2) and r == s)
    a = 0 if mode == 1 else r-3 if mode == 2 else r-1
    short = pr.through(n, 4, r)
    if mode == 3:
        short = min(short, common(n, r))
    k = min(r, 9)
    charge = 0 if r < 5 else max(3, k-3)
    extra = sum(z*((n-1)//b) for _, b, z in root.EXTRA.get(k, ()))
    total = sum(ranges.v(n, b, i) for i, b in [(0, s), (1, j), (2, a)])
    cap = pr.nonunit_max(n, 4, r)
    target = ranges.bound(n)+1-(n-1 if mode == 1 else 1)
    fees = premiums(n)

    def mean(m, i, b):
        return min(ranges.v(n, b, i)+fees[b], ((n-2)*(n-1-i)+fees[n-1])//(m-1))

    all_rows = mean(r, 0, s)+mean(r, 1, j)+mean(r, 2, a)
    omitters = mean(s, 1, j)+mean(s, 2, a)
    u2 = ranges.v(n, j, 1)+ranges.v(n, a, 2)+fees[j]+fees[a]
    v2 = ranges.v(n, s)+fees[s]
    if s > 4 and s+max(j+2, a+3) <= n:
        values = [blocks.block(n, s, 2, i, 1, b) for i, b in [(1, j), (2, a)] if b]
        width = max(s-1, max(t for y, t in values)+blocks.surplus(n, 2)[0])
        block = sum(y for y, t in values)
    else:
        # Unused. The total price on this part is less than n squared.
        block, width = n*n, 0
    fixed = [*ranges.intrinsic(n, r), *ranges.intrinsic(n, s), charge, extra,
             a, j, v2, u2, all_rows, omitters, block, width, 5*fees[1]]
    return target, cap, short, total, fixed


def test(proc, n, r, s, mode, p, q, refine):
    """Return None on success, otherwise the remaining position count.
    Send a final record exactly when p=q. Another round may raise the
    common lower bound on G from all positions still viable.
    """
    target, high, short, total, fixed = constants(n, r, s, mode)
    g = max(0, target-total-q)
    if g > high:
        return None

    def one(k):
        if k == 4:
            return 3*n*n
        value = labels.upper(n, 4, p, s, k, g, 1)
        if refine and p > 0 and n-1 >= 4*(k-2):
            value = min(value, labels.upper(n, 4, p, s, k, g, 4))
        return value

    def ask(save):
        print(int(save), *args, file=proc.stdin, flush=True)
        count, lo, hi = map(int, proc.stdout.readline().split())
        return count, lo, hi

    rounds = 4 if refine else 1
    for turn in range(rounds):
        single = one(5)+(30+n-2 if s == 4 else 3*s+n-3) if mode == 0 else 0
        args = [n, r, s, mode, p, q, g, high, short, target, one(r), one(s),
                ranges.inventory(n, p), *fixed, single]
        save = p == q and turn+1 == rounds
        count, lo, hi = ask(save)
        if not count:
            return None
        assert g <= lo <= hi <= high
        if g == lo:
            if p == q and not save:
                assert ask(True) == (count, lo, hi)
            break
        g, high = lo, hi
    return count


def scan(n, proc):
    ceiling = [first_remaining(n, b) for b in (False, True)]
    kept = 0
    for s in range(4, ranges.threshold(n)):
        for r in range(4, s+1):
            for mode in ((0, 1) if r == 4 else (1, 2, 3)):
                if r >= 6 and (n <= 36 or n == 37 and mode != 1):
                    continue  # The short prefix calculation
                if 37 <= n <= 53 and (r, s) in ((6, 6), (6, 7), (6, 8), (7, 7)):
                    six(n, r, s, mode)
                    continue
                todo = [(0, min(ceiling[mode == 1], pr.ordinary_max(n, 4, r)))]
                while todo:
                    p, q = todo.pop()
                    count = test(proc, n, r, s, mode, p, q,
                                 100*(q-p) < pr.stock(n, 4))
                    if count is None:
                        continue
                    if p == q:
                        kept += count
                    else:
                        mid = (p+q)//2
                        todo.extend(((p, mid), (mid+1, q)))
    return kept


def lists(proc, n, kept):
    """Read the exact positions that still require a coloring test.

    Reflect to c <= (n-1)/2. At r=5 the genuine counts now exclude
    quartets, of which at most six were genuine. At r=4 they agree.
    """
    from four import meter, placements

    print(file=proc.stdin, flush=True)
    first, second = map(int, proc.stdout.readline().split())
    assert first == kept and first >= second >= 0
    names = {(4, 0): 'L', (4, 1): 'M', (5, 1): 'Y', (5, 2): 'T', (5, 3): 'T'}
    bands = {}
    groups = {}
    hits = 0
    for _ in range(second):
        r, s, kind, h, c, p, g, u = map(int, proc.stdout.readline().split())
        tag = names[r, kind]
        assert 0 <= c <= (n-1)//2 and 0 <= h < n and 0 <= g <= u
        if (s, tag) not in bands:
            bands[s, tag] = placements.band(meter.grid(n, tag, s, 6))
        bounds = bands[s, tag]
        if not bounds:
            continue
        # Index the possible ranges of the nonunit count by the
        # actual number t of all retained genuine members.
        loss = 0 if r == 4 else 6
        key = (r, c, s, tag, h if r == 4 and s > 4 else -1)
        valid = False
        for t in range(max(0, p+g-loss), p+u+1):
            if t not in bounds:
                continue
            lo, hi = bounds[t]
            lo, hi = max(lo, g-loss, t-p), min(hi, u, t-p+loss)
            if lo <= hi:
                valid = True
                rows = groups.setdefault(key, {})
                a, b = rows.get(t, (n*n, 0))
                rows[t] = min(a, lo), max(b, hi)
        hits += valid
    return (first, second, hits), groups


def finish(graph, n, groups):
    """A calculation without phase restrictions is tried first.
    Only a failed test needs the six separate residue calculations.
    """
    from four import placements

    cells = {}
    for (r, c, s, tag, h), rows in groups.items():
        cells.setdefault((r, c), []).append((s, tag, h, rows))
    split = 0
    for (r, c), tasks in sorted(cells.items()):
        todo = []
        board = placements.Placement(graph, n, r, c, 6)
        for s, tag, h, rows in sorted(tasks, reverse=True):
            allowed = None if h < 0 else 1 << h
            try:
                board.close(tag, s, rows, allowed=allowed)
            except placements.Unresolved:
                todo.append((s, tag, rows, allowed))
        if todo:
            split += len(todo)
            for z in range(6):
                board = placements.Placement(graph, n, r, c, z)
                for s, tag, rows, allowed in todo:
                    board.close(tag, s, rows, allowed=allowed)
    return len(groups), split


def verify(proc, graph, n):
    stats, groups = lists(proc, n, scan(n, proc))
    return stats + finish(graph, n, groups)


def check(exe, graph_exe):
    from four import contacts, placements

    contacts.small_prices()
    graph = placements.Graph(graph_exe)
    try:
        with Popen([exe], stdin=PIPE, stdout=PIPE, text=True) as proc:
            for a, b in ((28, 34), (35, 39), (40, 45), (46, 57), (58, 79), (80, 105)):
                results = [verify(proc, graph, n) for n in range(a, b+1)]
                print("Positions", a, b, *map(sum, zip(*results)), flush=True)
            proc.stdin.close()
            extra = proc.stdout.read()
            assert proc.wait() == 0 and not extra
    finally:
        graph.close()

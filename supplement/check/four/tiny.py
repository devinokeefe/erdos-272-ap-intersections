"""Stronger contact estimates on at most 25 sites."""
from functools import cache
from math import isqrt

from common import grids


@cache
def ap(row):
    if not row:
        return False
    if row.bit_count() <= 2:
        return True
    start = (row & -row).bit_length()-1
    end = row.bit_length()-1
    pitch, rem = divmod(end-start, row.bit_count()-1)
    return rem == 0 and row == sum(1 << i for i in range(start, end+1, pitch))


def terminal(n, x):
    """All unpaid families at gap 6, up to the indicated diameter."""
    pair = (1 << x) | (1 << (x+6))
    pool = {pair}
    for d in (2, 3, 6):
        runs = {sum(1 << i for i in range(a, b+1, d))
                for a in range(x, -1, -d) for b in range(x+6, n, d)}
        pool.update({v | r for v in pool for r in runs})
    rows = sorted(v for v in pool if not ap(v))
    weights = [1 if any(ap(r ^ (1 << i)) for i in range(n)
                        if (r ^ pair) >> i & 1) else 2 for r in rows]
    graph = [sum(1 << j for j in range(i+1, len(rows)) if ap(r & rows[j]))
             for i, r in enumerate(rows)]
    exceptions = [[], []]
    count = 0

    def visit(union, private, chosen, cost, candidates):
        nonlocal count
        if chosen and not private:
            count += 1
            for q, price in enumerate((len(chosen), cost), 1):
                if price > union.bit_count()-4+q:
                    assert price == union.bit_count()-3+q
                    exceptions[q-1].append(chosen)
        while candidates:
            bit = candidates & -candidates
            candidates -= bit
            i = bit.bit_length()-1
            r = rows[i]
            visit(union | r, (private & ~r) | (r & ~union), chosen + (r,),
                  cost + weights[i], candidates & graph[i])

    visit(0, 0, (), 0, (1 << len(rows))-1)
    return exceptions, count


def check():
    for g in range(1, 25):
        for q in (1, 2):
            assert grids.support(25, g, q) <= max(g-3, 0)
            for D in grids.ideals(g):
                if g != 6 or D != (1, 2, 3):
                    assert grids.base(25, g, q, D) <= q-2
    # x reduced by reflection. Check both orientations in conflicts.
    lists = [[], []]
    count = 0
    for x in range(10):
        exceptions, volume = terminal(25, x)
        count += volume
        for q, group in enumerate(exceptions):
            for H in group:
                rev = tuple(int(f"{r:025b}"[::-1], 2) for r in H)
                lists[q].append((x, H))
                if x != 9:
                    lists[q].append((18-x, rev))
    for q, group in enumerate(lists, 1):
        for x, F in group:
            if q == 2:
                # Therefore none on 24 sites or fewer.
                assert any(r >> 24 for r in F)
            pair = (1 << x) | (1 << (x+6))
            for _, G in group:
                if any((r & pair) == pair for r in G):
                    continue
                # When q=1 all terminal rows are original.
                assert q == 1 and any(not ap(r & s) for r in F for s in G)
    print("Private-site terminal check", count, *(len(f) for f in lists), flush=True)


def saving(q, p):
    return 0 if p == 0 else isqrt(4*p+11) - 3 + q

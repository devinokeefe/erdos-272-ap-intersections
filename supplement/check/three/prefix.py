"""Short rows sharing a pair. The long-row inputs are Lemma five:six."""
from functools import cache
from itertools import combinations
from math import comb, gcd

from three.ranges import bound

U = [1381, 1558, 1698, 1896, 1640, 1793, 1756, 2273, 2208, 2151]
P = {0, 12}


def ap(X):
    row = sorted(X)
    return len({b-a for a, b in zip(row, row[1:])}) <= 1


def cost(X):
    value = 0
    for a, b, c in combinations(sorted(X), 3):
        pitch = gcd(c-a, b-a)
        if not set(range(a, c+1, pitch)) <= X:
            value += 1
    return value


def tails(k):
    """Remove P from every k-term progression through P."""
    for i, j in combinations(range(k), 2):
        d = 12//(j-i)
        yield {d*(x-i) for x in range(k)} - P


def saturated():
    parts = list(tails(3)) + list(tails(4)) + list(tails(5))
    sites = sorted(set.union(*parts))
    for size in (1, 2, 3):
        for labels in combinations(sites, size):
            X = set(labels)
            if all(any(x in T and T <= X for T in parts) for x in X):
                yield X


def optimizer(rows, sites, q):
    gain = [q-cost(P | X) if q else 1 for X in rows]
    masks = [sum(1 << sites.index(x) for x in X) for X in rows]
    incompatible = [sum(1 << j for j, Y in enumerate(rows) if
                        j > i and not ap(P | (X & Y)))
                    for i, X in enumerate(rows)]

    @cache
    def best(excluded, fee):
        @cache
        def search(i, used, out):
            if i == len(rows):
                return 0
            v = search(i+1, used, out)
            if out >> i & 1:
                return v
            extra = masks[i] & ~used
            paid = sum(z for j, z in enumerate(fee) if extra >> j & 1)
            return max(v, gain[i]-paid+search(i+1, used | masks[i],
                                              out | incompatible[i]))

        value = search(0, 0, excluded)
        search.cache_clear()
        return value
    return best


def sole(n, q):
    rows = [X for X in saturated() if len(X) >= 2]
    sites = sorted(set.union(*rows))
    best = optimizer(rows, sites, q)
    return q+(n-2)*(q-2)+best(0, (q-2,)*len(sites))


def runs(n, K):
    """All maximal strings at one pitch, of length at least two."""
    for d in range(1, n):
        for x in range(n):
            if x >= d and x-d not in K:
                continue
            L = set()
            for z in range(x, n, d):
                if z in K:
                    break
                L.add(z)
            if len(L) >= 2:
                yield L


def several(n, q):
    rows = list(saturated())
    sites = sorted(set.union(*rows))
    best = optimizer(rows, sites, q)
    score = 0
    for h in range(n//2):
        for g in range(1, n-2*h):
            K = {h, h+g}
            board = set(range(n))-K
            where = {12*(x-h)//g: x for x in board if 12*(x-h) % g == 0}
            absent = sum(1 << j for j, X in enumerate(rows) if
                         not X <= where.keys())
            exceptional = set()
            for label, in tails(3):
                if label in where:
                    for x, y in combinations(sorted(K | {where[label]}), 2):
                        exceptional.update((2*x-y, 2*y-x))
                        if (x+y) % 2 == 0:
                            exceptional.add((x+y)//2)
            for L in runs(n, K):
                fee = {x: q-1 if x in L else q-3+int(x in exceptional)
                       for x in board}
                out = absent
                for j, X in enumerate(rows):
                    if len(X) == 1 and where.get(next(iter(X))) not in L:
                        out |= 1 << j
                weight = tuple(fee.get(where.get(x), 0) for x in sites)
                score = max(score, sum(fee.values())+best(out, weight))
    return score


def check():
    rows = [X for X in saturated() if len(X) <= 2]
    sites = sorted(set.union(*rows))
    assert optimizer(rows, sites, 0)(0, (1,)*len(sites)) == 3
    # Unit prices for the allowance used with the tail computation.
    for size, excess in ((1, 8), (2, 5)):
        rows = [X for X in saturated() if len(X) >= size]
        sites = sorted(set.union(*rows))
        assert optimizer(rows, sites, 0)(0, (1,)*len(sites)) == excess
    # Embed in the largest order of the group when evaluating the short rows.
    for a, b, q in [(28, 31, 14), (32, 34, 14), (35, 35, 15), (36, 36, 15), (37, 37, 15)]:
        one = sole(b, q)
        many = several(b, q) if b < 37 else 0
        for n in range(a, b+1):
            D = comb(n, 3)-(n-1)**2//4
            assert D+U[n-28]+max(one, many) < q*(bound(n)+1)
        print("Short prefix", a, b, one, many, flush=True)

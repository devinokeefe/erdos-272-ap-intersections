"""Root, pair and AP triple prices in the quartet bounds.
Labels of variables, conditions on charts and coverage are reconstructed here.
"""

from collections import Counter, defaultdict
from itertools import combinations
from math import lcm

from archive import blocks, integers
from board import first, pitch, span

# Level is the support size, except 5 for the unrooted test at n=23.
# A cap on all quartets can also be applied just to the retained ones.
# The prices use M, except M-4 at n<=22 and for pairs at n=23.
PAIRS = {21: 519, 22: 528, 23: 537}
TRIPLES = {21: 370, 22: 455, 23: 562}
ROOTS = {23: 240, 24: 166, 25: 12, 26: 17, 27: 30}


def required(n, level):
    if level == 5:
        assert n == 23
        return 181
    return {1: ROOTS, 2: PAIRS, 3: TRIPLES}[level][n]


def cap(n, level):
    if level == 2:
        return 75
    if level == 3:
        return {21: 44, 22: 44, 23: 999}[n]
    return 999


def positions(B, size):
    n = B.n
    if size == 5:
        return [(0, range(12))]
    if size == 3 and n == 23:
        return [(T, range(12)) for T in B.legal if T.bit_count() == 3]
    return [
        (F, range(n))
        for F in B.legal
        if F.bit_count() == size and first(F) + F.bit_length() <= n
    ]


def model(B, candidates, level, F):
    """Compute price times the minimum family size less the triple budget.

    Also return the activation costs and the positive gains. A pivot
    restriction only changes the set of eligible rows.
    """
    alpha = {1: 4, 5: 0}.get(level, 1)
    costs = B.weights(lambda t: 1 + alpha * bool(t & F))
    budget = sum(costs.values())
    scale = 10 if level == 5 else 14
    gains = {}
    for r, ts in candidates:
        s = r.bit_count()
        if level == 5:
            price = 4 if s == 4 else 10
        elif level == 1 and B.n <= 26:
            price = 14 if s > 5 or r & F else 3 if s == 4 else 6
        elif s <= 5 and not r & F:
            continue
        else:
            price = 5 if s == 4 and level != 1 else 14
        if len(ts) < price:
            g = price - len(ts) - alpha * sum(bool(t & F) for t in ts)
            if g > 0:
                gains[r] = g
    target = B.B + 1
    if B.n <= 22 or (B.n == 23 and level == 2):
        target -= 4
    return scale * target - budget, costs, gains


def measure(B, data, level, F, rec):
    base, costs, gains = data
    lo, hi, d = integers(rec, "lo", "hi", "den")
    assert 0 <= lo <= hi < B.n and d > 0
    rows = {r for r in gains if span(r, lo, hi)}
    period = lcm(*(pitch(r) for r in rows if r in B.legal))
    N = B.N
    phases = range(N, N + period)
    assert 1 <= period < N
    bal = {R: -gains[R] * d for R in rows}
    bal.update({-H: v * d for H, v in costs.items()})
    bal.update(dict.fromkeys(phases, 0))

    def clique(names):
        assert len(set(names)) == len(names)
        if any(i >= N for i in names):
            assert all(i in phases for i in names)
            return
        hulls = [-i for i in names if i < 0]
        group = [i for i in names if i > 0]
        assert len(hulls) <= 1
        assert all(r & H and r & H not in B.legal for r in group for H in hulls)
        if level != 3:
            B.incompatible(group)
            return
        for r, s in combinations(group, 2):
            meet = r & s
            if meet not in B.legal:
                continue
            # A repeated quartet triple cannot meet F in just one site.
            assert B.n != 23 and r.bit_count() == s.bit_count() == 4
            assert meet.bit_count() == 3 and (meet & F).bit_count() == 1

    B.expand(rec)
    value = 0
    for weight, rhs, plus, minus in rec["rules"]:
        assert type(weight) is type(rhs) is int and weight > 0
        assert all(type(i) is int and i in bal for i in plus + minus)
        if rhs == 1:
            assert not minus
            clique(plus)
        elif rhs > 1:
            assert not minus and len(set(plus)) == len(plus)
            assert cap(B.n, level) <= rhs < 999
            assert all(i in rows and i.bit_count() == 4 for i in plus)
        elif not minus:
            assert rhs == 0 and level == 3 and B.n != 23
            assert all(r in rows and r & F and r & F not in B.legal for r in plus)
        elif minus[0] < 0:
            assert rhs == 0 and len(minus) == len(plus) == 1
            assert abs(plus[0]) < N and (-minus[0]) & ~abs(plus[0]) == 0
        else:
            assert rhs == 0
            (r,) = plus
            assert r in rows and r in B.legal
            h = pitch(r)
            assert period % h == 0 and sorted(minus) == list(phases[first(r) % h :: h])
        value += weight * rhs
        for i in plus:
            bal[i] += weight
        for i in minus:
            bal[i] -= weight
    total = value - sum(v for v in bal.values() if v < 0)
    return lo, hi, base - total // d


def check(B):
    levels = {
        21: (2, 3), 22: (2, 3), 23: (1, 2, 3, 5), 24: (1,),
        25: (1,), 26: (1,), 27: (1,),
    }[B.n]
    candidates = [(r, tuple(B.intrinsic(r))) for r, _ in B.ordinary(14) if r.bit_count() >= 4]
    expected = {(i, F): p for i in levels for F, p in positions(B, i)}
    recent, counts, proved = None, Counter(), defaultdict(dict)
    for rec in blocks("supports", B.n):
        level, F = integers(rec, "level", "support")
        assert (level, F) in expected
        if recent != (level, F):
            recent = level, F
            data = model(B, candidates, level, F)
        lo, hi, bound = measure(B, data, level, F, rec)
        p = proved[level, F]
        for i in range(lo, hi + 1):
            if i not in p or bound > p[i]:
                p[i] = bound
        counts[level] += 1
    minima = {}
    for (i, F), pivots in expected.items():
        assert set(pivots) <= proved[i, F].keys()
        low = min(proved[i, F][v] for v in pivots)
        assert low >= required(B.n, i), (B.n, F, i, low)
        minima[i] = min(minima.get(i, low), low)
    print("support prices", B.n, len(candidates), "intervals", dict(counts),
          "minima", minima, flush=True)

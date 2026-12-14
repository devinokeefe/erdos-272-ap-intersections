"""Exact upper bounds for two lists and the associated interval savings.

The public block and saving functions have no file dependencies.
All combinatorial optimization below is exhaustive or an upper relaxation.
"""
from functools import cache, lru_cache
from itertools import accumulate
from math import isqrt

if __package__:
    from . import grids
else:
    import grids

if not __debug__:
    raise RuntimeError("Enable assertions")


@lru_cache(60000)
def adjustments(n, g, q, S):
    """Map interior masks to their possible positive correction."""
    best = {0: 0}
    for D in grids.ideals(g):
        b = grids.base(n, g, q, D) + S
        if b > 0:
            v = min(b, grids.reserved(n, g, q, D))
            if v > 0:
                mask = grids.sites(g, D)
                best[mask] = max(v, best.get(mask, 0))
    return best


@lru_cache(4096)
def side_table(n, q, L, S, T, retained=28):
    """Upper bounds on the scaled correction for at most j contacts
    on one side of a site. Masks of smaller gaps become exclusions.
    """
    assert q >= 1 and L >= 2 and S >= 0 and T >= 0 and retained >= 1
    K = 12 if q <= 3 else 7
    targets = []
    for g in range(1, n):
        full = max(adjustments(n, g, q, S).values())
        marked = adjustments(n, g, q, T)
        high = full + (L-1)*max(marked.values())
        if high:
            targets.append((high, g, full, marked))
    targets.sort(key=lambda t: -t[0])
    # For the rest, ignore every restriction except the number of targets.
    extra = list(accumulate((t[0] for t in targets[retained:retained+K]), initial=0))
    data, prior = [], 0
    for high, g, full, marked in sorted(targets[:retained], key=lambda t: t[1]):
        fees = {}
        for mask, v in marked.items():
            key = mask & prior
            fees[key] = max(fees.get(key, 0), full+(L-1)*v)
        # Suppress any choice no better than a less restrictive choice.
        choices = [(k, v) for k, v in fees.items()
                   if not any(j != k and (j & k) == j and w >= v for j, w in fees.items())]
        data.append((1 << g, choices))
        prior |= 1 << g

    @lru_cache(200000)
    def search(i, banned, count):
        if i < 0 or count == 0:
            return (0,)*(count+1)
        bit, choices = data[i]
        if bit & banned:
            return search(i-1, banned ^ bit, count)
        result = list(search(i-1, banned, count))
        for mask, value in choices:
            tail = search(i-1, banned | mask, count-1)
            for j, w in enumerate(tail, 1):
                result[j] = max(result[j], value+w)
        return tuple(result)

    opt = search(len(data)-1, 0, K)
    search.cache_clear()
    return tuple(max(opt[j-i]+extra[i] for i in range(min(j+1, len(extra))))
                 for j in range(K+1))


@cache
def side(n, q, L, S, T, j):
    table = side_table(n, q, L, S, T)
    if j < len(table):
        return table[j]
    return min(j*score//i for i, score in enumerate(table[1:], 1))


@cache
def star(n, q, L, S, T, j):
    p = (n, q, L, S, T)
    return max(side(*p, i)+side(*p, j-i) for i in range(j+1))


@cache
def ordering(n, q, L, S, T, a, b):
    if not a or not b:
        return 0
    p = (n, q, L, S, T)
    return max(side(*p, b)+ordering(*p, a-1, b),
               side(*p, a)+ordering(*p, a, b-1))


@lru_cache(200000)
def block(n, m, q, e, a, b, limit=5):
    """Return (upper bound, width) for q-clipped charges of rows of
    size >= m avoiding e sites and meeting disjoint lists of sizes a,b.
    'limit' allows restricting the choice of multiplier.
    """
    assert m >= 5 and q >= 1 and a >= 1 and b >= 1 and e >= 0 and 3 <= limit <= 5
    assert e+a+b+m <= n
    result = []
    for L in range(3, limit+1):
        if L >= 4 and (m < 8 or q < 2):
            continue
        S, T = max(0, m-2-q), max(0, m-2-max(q, L-1))
        raw = n-e-2-S + (L-1)*(n-e-a-b-T)
        pars = (n, q, L, S, T)
        fee = min(a*star(*pars, b), b*star(*pars, a), ordering(*pars, a, b))
        result.append(((a*b*raw+fee)//L, n-e-raw//L))
    return min(result)


@cache
def surplus(n, q):
    terms = [(grids.support(n, g, q), g) for g in range(1, n)]
    return max(r for r, g in terms), max(r+1-g for r, g in terms)


def capacity(m, H, v):
    """Count upper bound by length. m >= 1, H >= m-1."""
    assert H >= m-1 and v >= 0
    if v <= H:
        all_lengths = H*(H+1)//2 + v*(v+1)//2
    else:
        all_lengths = (H+v+1)**2//4
    return all_lengths - m*(m-1)//2


@cache
def save(p, m, H):
    """Invert the length bound without floating point."""
    assert p >= 0 and m >= 1 and H >= m-1
    lo, hi = -1, 1
    while capacity(m, H, hi) < p:
        hi *= 2
    while lo+1 < hi:
        mid = (lo+hi)//2
        if capacity(m, H, mid) >= p:
            hi = mid
        else:
            lo = mid
    return hi


def saving(n, m, q, p, terms):
    """Deduction from a SUM of block bounds. Here p is a lower bound
    on the number of assigned ordinary intervals of length at least m,
    and terms lists (a,b,h) for the respective blocks.
    """
    assert terms and p >= 0 and m >= 1
    r0, r1 = surplus(n, q)
    H = max(m-1, max(h for a, b, h in terms) + r0)
    widths = []
    for a, b, h in terms:
        assert min(a, b, h) >= 1
        multiplicity = 1 if a*b == 1 else (2 if min(a, b) == 1 else 3)
        widths.extend([h+r1]*multiplicity)
    w = max(widths)
    D = sum(z*z for z in widths)-w*w
    second = isqrt(4*p-D-1)+1-w if 4*p > D else 0
    return max(save(p, m, H), second)

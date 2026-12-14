"""Counting intervals at a position (pivot, short-row site).

The stock loss for nonunit genuine members also uses five.native.missed,
the estimate for rows missing the common segment on one pitch.
"""
from functools import cache, lru_cache
from math import comb, gcd

from five import native
from six.holes import TAGS
from four.contacts import slots, saving, INF
from four.labels import stock, nonunit


def tri(x):
    return x*(x+1)//2 if x > 0 else 0


def cells(a, b, z, k):
    if min(a, b) <= 0:
        return 0
    t = k-z
    return a*b-tri(t)+tri(t-a)+tri(t-b)-tri(t-a-b)


def line(n, c, h, d, r, k):
    """APs in residue r mod d of length >=k straddling [h,c]."""
    left = (h-r)//d
    right = (c-1-r)//d+1
    return cells(left+1, (n-1-r)//d+1-right, right-left+1, k)


def phase(z, d):
    if z == 6:
        return range(d)
    assert 0 <= z < 6
    j = gcd(d, 6)
    return range(z % j, d, j)


@lru_cache(200000)
def plain(n, c, d, z, k):
    return max(line(n, c, c, d, r, k) for r in phase(z, d))


@lru_cache(100000)
def inventory(n, m, c, h, s, z=6):
    """F, O, g from ordinary hits and misses of h, and nonunit maxima.
    z=6 omits the congruences. Includes the shorter rows through h.
    """
    if h > c:
        return inventory(n, m, n-1-c, n-1-h, s, z if z == 6 else (n-1-z) % 6)
    s = max(s, m)
    F = line(n, c, h, 1, 0, m)
    O = plain(n, c, 1, z, s)-line(n, c, h, 1, 0, s)
    g = 0
    for d in range(2, (n-1)//(m-1)+1):
        r = h % d
        best = plain(n, c, d, z, s)
        if s > m and r in phase(z, d):
            short = line(n, c, h, d, r, m)-line(n, c, h, d, r, s)
            best = max(best, line(n, c, c, d, r, s)+short)
        g += best
    return F, O, g


@cache
def tariff(code):
    lst = TAGS[6 if code == 6 else 5]
    return lst+[(-1, 2, 1)] if code == 4 else lst


@lru_cache(100000)
def weight(code, a, b):
    """Weight of non-AP triples at zero in the interval [-a,b]."""
    total = comb(a+b, 2)-a//2-b//2-min(a, b)
    for u, v, t in tariff(code):
        if u > 0:
            total += t*(a//v+b//v)
        else:
            total += t*(min(a//(-u), b//v)+min(b//(-u), a//v))
    return total


def capacity(n, h, code):
    N = n-1
    x = weight(code, h, N-h)
    # U also counts pairs making three-term APs.
    if code == 0:
        x += h//2+(N-h)//2+min(h, N-h)
    return x


@lru_cache(5000)
def protected(n, m, code, w):
    """With h as zero, oriented so that the pivot is w >= 0."""
    best = [INF]*((n+1)**2//4+1)
    best[0] = 0
    for a in range(n-w):
        for b in range(w, n-a):
            size = cells(a+1, b-w+1, w+1, m)
            if size <= 0:
                continue
            free = (max(0, a+1-max(0, m-1-w)) +
                    max(0, b-max(m-2, w)) + max(0, min(a, b)-w))
            pay = weight(code, a, w)+weight(code, 0, b)-weight(code, 0, w)
            best[size] = min(best[size], pay-free)
    low = INF
    for i in range(len(best)-1, 0, -1):
        low = min(low, best[i])
        best[i] = max(0, low+i)
    return best


@lru_cache(80)
def frontier(n, m, s):
    # A position with smaller capacities and greater distance to
    # the pivot may be dropped for the coarse envelope only if
    # the protected charge is monotone. Use the simpler rule with
    # equal distance.
    out = []
    for w in range(n):
        group = set()
        for h in range(n-w):
            group.add(inventory(n, m, h+w, h, s))
        keep = []
        for F, O, g in sorted(group, reverse=True):
            if any(Y >= O and Z >= g for _, Y, Z in keep):
                continue
            keep.append((F, O, g))
        out.extend((V, F, O, w) for F, O, V in keep)
    return sorted(out, reverse=True)


@cache
def maximum(n, code):
    return max(capacity(n, h, code) for h in range(n))


@lru_cache(80000)
def envelope(n, m, s, code, p, g):
    floor = INF
    gain = -1
    Omax = Fmax = 0
    for G, F, O, w in frontier(n, m, s):
        if G < g:
            break
        if F+O < p:
            continue
        gain = max(gain, G)
        Fmax = max(Fmax, F)
        Omax = max(Omax, O)
        if floor:
            floor = min(floor, protected(n, m, code, w)[max(0, p-O)])
        if floor == 0 and min(Fmax, Omax) >= p:
            break
    return gain, maximum(n, code)-floor, max(0, p-Omax), max(0, p-Fmax)


def located(n, m, code, p, c, h, F, O):
    f = max(0, p-O)
    remaining = capacity(n, h, code)-protected(n, m, code, abs(c-h))[f]
    return remaining, f, max(0, p-F)


@cache
def hits(n, s, z):
    """Terms meeting the common segment, in the length-four version."""
    if s+z > n:
        return INF
    cross = slots(n, 2, ((4, 0, z, 4),))
    ordered = slots(n, 2, ((4, 0, 1, s),) +
                    tuple((4, i, 1, 3) for i in range(1, z)))
    if s == 4 and z == 1:
        ordered = 0
    return max(cross, ordered)


@lru_cache(100000)
def pitch4(n, s, p, W, d):
    T = (n-1)//d+1
    best = 0
    deduction = saving(2, max(0, p-stock(d-1, 4)), 0)
    for z in range(max(1, 8-T), T+1):
        if (T+2-z)**2//4-tri(4-z) <= best:
            break
        need = W-hits(n, s, z)+deduction
        for x in range((n-1-d*(z-1))//2, max(0, d*(4-z))-1, -1):
            a, b = x//d, (n-1-x)//d-z+1
            area = (a+1)*(b+1)-tri(4-z)
            if z+b < 4 or area <= best:
                continue
            if need <= 0:
                best = area
                continue
            # Find a necessary number of missing cells by bisection.
            lo, hi = -1, area-best
            while hi > lo+1:
                j = (lo+hi)//2
                if native.missed(n, 4, p, d, z, x, a, b, j) >= need:
                    hi = j
                else:
                    lo = j
            best = max(best, area-hi)
    return best


@lru_cache(30000)
def stock_limit(n, m, s, p, W):
    if m == 4:
        return sum(pitch4(n, s, p, W, d) for d in range(2, (n-1)//3+1))
    # For a longer tail use the prefix up to m, with all the
    # original rows, as witnesses.
    loss = sum(native.pitch(n, m, m, max(s, m), p, W, d)
               for d in range(2, (n-1)//(m-1)+1))
    return nonunit(n, m)-loss

"""Direct estimates for the occupied points of a nonunit pitch."""
from functools import cache, lru_cache
from math import comb, gcd, isqrt

from common import grids, blocks


def stock(n, m):
    return sum(min(j, n + 1 - j) for j in range(m, n + 1))


def tri(n):
    return n * (n + 1) // 2 if n > 0 else 0


def ceilroot(n):
    return 1 + isqrt(n - 1) if n > 0 else 0


@cache
def gap(d, h):
    v = d
    while (common := gcd(v, h)) > 1:
        v //= common
    return v, d * h // v


@cache
def pair_bound(m, t, v, room):
    """Residual site budget on a group of rows with the same two contacts."""
    bound = 2 * max(0, room)
    for j in range(2, max(2, m - t) + 1):
        reserve = max(0, m - 2 - j)
        if room < reserve:
            return 0
        fee = grids.correction(t, v, j, reserve)
        bound = min(bound, 2 * (room - reserve + fee) // j)
    return bound


@lru_cache(100000)
def ordinary(n, m, P, x, y, D):
    """Contribution forced by genuine ordinary intervals containing x,y."""
    g = y - x
    need = P - stock(n, m) + (x + 1) * (n - y) - tri(m - g - 1)
    if need <= 0:
        return 0
    L = g - 1 + ceilroot(4 * need)
    return L - 1 - (L - 1) // D


@lru_cache(200000)
def missed(n, m, P, d, z, start, a, b, budget):
    """Bound W2 on rows avoiding the common segment of the pitch-d intervals."""
    early = 0
    late = []
    end = start + d * (z - 1)
    for h in range(z + 1, min(z + a + b, max(m, z) + budget + 1)):
        v, D = gap(d, h)
        groups = []
        for i in range(max(1, h - z + 1 - b), min(a, h - z) + 1):
            j = h - z + 1 - i
            w = m - z
            absent = i * j - tri(w) + tri(w - i) + tri(w - j) - tri(w - i - j)
            if absent > budget:
                continue
            x, y = start - d * i, end + d * j
            t = 1 + x // D + (n - 1 - x) // D
            spare = budget - absent + tri(m - h - 1)
            u = max(0, a - i - spare // (b - j + 1))
            r = max(0, b - j - spare // (a - i + 1))
            forbidden = h - 1 + u - u // h + r - r // h
            forbidden = max(forbidden, ordinary(n, m, P, x, y, D))
            groups.append(pair_bound(m, t, v, n - 2 - forbidden))
        T = 1 + (n - 1) // D
        radius = 2 * (T - 1 + isqrt(max(0, n - 2 * T - h + 2)))
        for rank, val in enumerate(sorted(groups, reverse=True)):
            if rank:
                val = min(val, radius)
            if h <= m:
                early += val
            else:
                late.append(val)
    return early + sum(sorted(late, reverse=True)[:budget])


@cache
def design(n, m, q, widths, last=()):
    pieces = [(m0, i, 1, b) for i, (m0, b) in enumerate(widths)]
    if last:
        k, a, b = last
        pieces.append((k, len(widths), a, b))
    if any(k + e + a + b > n for k, e, a, b in pieces):
        return 10**8, ()
    total = 0
    order = []
    for k, e, a, b in pieces:
        value, side = blocks.block(n, k, q, e, a, b)
        total += value
        order.append((a, b, side))
    return total, tuple(order)


@cache
def cost(n, m, q, P, widths, last=()):
    value, order = design(n, m, q, widths, last)
    if order and P:
        value -= blocks.saving(n, m, q, P, order)
    return value


@cache
def hits(n, m, b, s, d, z, p):
    """Center meets all b-witnesses, or one of them avoids it."""
    if z == 1 and b == s:
        return 0
    return cost(n, m, 2, max(0, p - stock(d - 1, m)),
                ((m, s),) + ((m, b - 1),) * (z - 1))


@cache
def avoids(n, m, c, x):
    if c > x:
        return avoids(n, m, n - 1 - c, n - 1 - x)
    return sum(min(c + 1, max(0, j + 2 - m)) for j in range(c, x))


@lru_cache(200000)
def cross(n, m, b, p, d, x, z):
    value, spec = design(n, m, 2, (), (m, z, b))
    if not p or not spec:
        return value
    H = spec[0][2] + blocks.surplus(n, 2)[1]
    end = x + d * (z - 1)
    return value - min(sum(max(0, ceilroot(4 * (p - avoids(n, m, c, y)) - H * H) - H)
                           for y in range(x, end + 1, d))
                       for c in range(x, end + 1))


@lru_cache(200000)
def top(n, m, b, s, p, d, x, z):
    base = cost(n, m, 2, max(0, p - stock(d - 1, m)), ((m, s),) * z)
    return min(base, max(hits(n, m, b, s, d, z, p), cross(n, m, b, p, d, x, z)))


@lru_cache(150000)
def pitch(n, m, b, s, p, w, d, extra=0):
    """Loss from pitch-d stock.  b is an upper bound for r, s for the last loss."""
    assert 5 <= m <= b <= s and n >= 2 * b
    assert p >= 0 and d >= 2 and extra >= 0
    T = (n - 1) // d + 1
    best = 0
    for z in range(max(1, 2 * m - T), T + 1):
        if (T + 2 - z) ** 2 // 4 - tri(m - z) <= best:
            break
        for x in range((n - 1 - d * (z - 1)) // 2, max(0, d * (m - z)) - 1, -1):
            a, r = x // d, (n - 1 - x) // d - z + 1
            if z + r < m:
                continue
            area = (a + 1) * (r + 1) - tri(m - z)
            if area <= best:
                continue
            amount = w - top(n, m, b, s, p, d, x, z)
            if amount <= 0:
                best = area
                continue
            lo, hi = -1, area - best - 1
            if missed(n, m, p + extra, d, z, x, a, r, hi) < amount:
                continue
            while hi > lo + 1:
                j = (lo + hi) // 2
                if missed(n, m, p + extra, d, z, x, a, r, j) >= amount:
                    hi = j
                else:
                    lo = j
            best = area - hi
    return stock(T, m) - best

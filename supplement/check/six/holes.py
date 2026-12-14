"""Rooted private-pair weights and vacancies in the ordinary interval diagram."""
from functools import lru_cache
from math import comb, isqrt


# Extra weights for deficient pairs at signed multiples of each primitive pair.
TAGS = {
    5: [(-2, 3, 1), (-1, 4, 1), (1, 4, 1), (1, 6, 2), (3, 4, 1)],
    7: [(-2, 3, 1), (-1, 4, 3), (-1, 9, 1), (1, 6, 4),
        (3, 8, 1), (3, 10, 2), (4, 9, 1), (7, 12, 1)],
    8: [(-2, 3, 1), (-2, 5, 1), (-1, 4, 2), (-1, 6, 1),
        (1, 6, 2), (1, 14, 1), (2, 9, 1), (3, 8, 2),
        (3, 10, 2), (4, 15, 1), (5, 8, 1), (5, 12, 2)],
    9: [(-3, 4, 2), (-2, 5, 3), (-1, 4, 1), (-1, 6, 2),
        (1, 6, 2), (1, 8, 3), (1, 9, 1), (1, 12, 2),
        (3, 10, 4), (4, 9, 1), (5, 12, 2), (7, 18, 1), (9, 14, 1)]
}
TAGS[6] = TAGS[7] + [(-2, 3, 1), (2, 9, 1)]


def gamma(n, k):
    """Maximum extra weight allocated at a single root."""
    assert k <= n and (k == 5 or n <= (240 if k == 9 else 200))
    return sum((n - 1) // b * v for _, b, v in TAGS[k])


def _root(x, y, r, i, budget, k, extra):
    """Charge at the root i units from the pivot towards the x end."""
    a = x - i
    t = budget + (x - r) * (y - r)
    same = comb(a, 2) + comb(y, 2)
    best = 0
    # f,g are the uncovered outer widths. With f fixed the largest g
    # maximizes the bound: each increment saves at least one on its side.
    for f in range(1 + min(x - r, budget // (r + 1))):
        g = min(y - r, (budget - (r + 1) * f) // (r + 1 - i))
        deficient = same - comb(a - f, 2) - comb(y - g, 2) + min(a * y, t - f - g)
        best = max(best, deficient)
    return (best + extra) // (k - 3)


def _charge(x, y, r, budget, h, k, extra, w):
    """Can some partition of brackets still reach w?"""
    assert x >= r >= 0 and y >= r and h >= 0 and budget >= 0
    if h >= r * (r + 1):
        return True
    right = [0]
    for j in range(1, 1 + h // (r + 1)):
        right.append(right[-1] + _root(y, x, r, j, budget, k, extra))
    left = 0
    for u in range(1 + h // (r + 1)):
        left += _root(x, y, r, u, budget, k, extra)
        rest = h - (r + 1) * u
        for v in range(1 + rest // (r + 1 - u)):
            count = rest - (r + 1 - u) * v
            # Maximize the sum of the two mean lengths, buying the
            # less expensive first, then truncate the total charge.
            a, b, c, d = r - u, r - v, y - r, x - r
            if b < a:
                a, b, c, d = b, a, d, c
            if budget <= a * c:
                marks = count * budget // a
            else:
                marks = count * c + min(count * d, count * (budget - a * c) // b)
            if left + right[v] + marks >= w:
                return True
    return False


@lru_cache(65536)
def raw(n, k, p, w, step=1, cut=None):
    """Lower bound H including short cells, given P >= p and W >= w."""
    assert p >= 0 and w >= 0 and step >= 1
    extra = gamma(n, k)
    if cut is None:
        cut = max(0, (n + 1)**2 // 4 - p + 1)
    assert cut >= 0
    if not p or not w:
        return 0

    def possible(lo, hi):
        for x in range((n - 1) // 2, -1, -1):
            y = n - 1 - x
            t = (x + 1) * (y + 1) - p - lo
            if t < 0:
                break
            # Smallest r with (x-r)(y-r) <= t.
            first = max(0, (n - isqrt((x - y)**2 + 4 * t)) // 2)
            for r in range(first, x + 1):
                budget = t - (x - r) * (y - r)
                if _charge(x, y, r, budget, min(hi, lo + budget), k, extra, w):
                    return True
        return False

    # Split intervals of H into smaller ranges only as necessary.
    def visit(a, b):
        lo = a * step
        hi = min(b * step, cut) - 1
        if not possible(lo, hi):
            return cut
        if a + 1 == b:
            return lo
        c = (a + b) // 2
        first = visit(a, c)
        return first if first < cut else visit(c, b)

    return visit(0, (cut + step - 1) // step) if cut else 0

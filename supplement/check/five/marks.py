"""Ordinary rectangles with missing brackets on all four strips.

To use as a library include the parent check/ folder on sys.path.
"""
from collections import Counter
from functools import cache, lru_cache

from common.blocks import block
from six.holes import TAGS
from .runtime import worker


@cache
def taglist(n, k, l):
    def count(m):
        fees = Counter()
        for x, y, w in TAGS[m]:
            for i in range(1, 1 + (n - 1) // y):
                for sign in (-1, 1):
                    fees[x * sign * i, y * sign * i] += w
        return fees

    base = count(k)
    if k == 7:
        for a, b in ((-2, 5), (5, 8), (7, 12)):
            for j in range(1, 1 + (n - 1) // b):
                for t in (-j, j):
                    base[a * t, b * t] += 1
    union = base | count(l)
    return tuple(a for x, y in union for a in (x, y, base[x, y], union[x, y]))


@lru_cache(200000)
def profile(n, k, p, step=1, l=0, low=0, high=None):
    """Upper W and (k-4)W+2C for low <= H <= high.

    P >= p genuine ordinary rows have lengths >= k. All charged crooked
    members have size >= k. Optionally those shorter than l share a site.
    H includes all covered vacancies, even those too short to be rows.
    """
    assert 20 <= n <= 200 and 5 <= k <= 9
    assert 1 <= step <= n
    assert 8 * p > (n + 1)**2 and 4 * p <= (n + 1)**2
    if l == 0:
        l = k
    assert k <= l <= 9
    if high is None:
        high = (n + 1)**2 // 4 - p
    assert 0 <= low <= high <= (n + 1)**2 // 4 - p
    small = block(n, k, 2, 0, 1, 1)[0] if l > k else 0
    proc = worker("marks")
    print(n, k, l, small, p, low, high, step, *taglist(n, k, l),
          file=proc.stdin, flush=True)
    W, Q = map(int, proc.stdout.readline().split())
    if k > 7:
        Q = k * W  # Only W has been bounded directly in this regime.
    return W, min(Q, (k - 2) * W)


@lru_cache(100000)
def raw(n, k, p, w, step=1, C=0, l=0):
    """Additional lower bound on covered vacancies, including short cells.

    w and C are lower bounds on the clipped charge and crooked count.
    Returning one plus the entire vacancy budget excludes the input.
    """
    assert w >= 0 and C >= 0 and 1 <= step <= n
    if 8 * p <= (n + 1)**2 or w == 0:
        return 0
    cut = (n + 1)**2 // 4 - p + 1
    assert cut > 0

    def find(low, high):
        U, V = profile(n, k, p, step, l, low, high)
        if U < w or V < (k - 4) * w + 2 * C:
            return cut
        if high - low < step:
            return low
        mid = (low + high) // 2
        value = find(low, mid)
        return value if value < cut else find(mid + 1, high)

    return find(0, cut - 1)

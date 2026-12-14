"""Rooted supplementary prices for all sizes at least k on up to 79 sites."""
from functools import cache
from itertools import combinations
from math import comb, gcd
from . import holes, prices

# Rows indexed by k, ordinary price on deletion distance >=2, price at
# distance one, multiplier of the rooted bound, and common denominator.
# Each triple adds its third component after multiplying through.
TABLE = {
    (6, 21, 15, 10, 8): [
        (-2,3,32), (-1,4,10), (-1,5,8), (1,4,12), (1,6,22), (2,5,15),
        (2,7,8), (2,9,17), (3,4,3), (3,5,9), (3,8,13), (5,6,1)],
    (6, 31, 21, 11, 4): [
        (-2,3,16), (-1,5,1), (1,4,5), (1,5,4), (1,6,5), (1,7,5),
        (2,5,8), (2,7,4), (2,9,8), (3,4,6), (3,5,3), (3,8,2)],
    (6, 32, 21, 17, 6): [
        (-2,3,18), (-1,2,4), (-1,5,5), (1,4,5), (1,6,5), (1,7,11),
        (2,5,10), (2,9,14), (3,4,10), (3,5,7), (4,7,4), (5,12,2)],
    (6, 42, 28, 9, 2): [
        (-2,3,6), (-1,2,2), (-1,5,2), (2,5,6), (2,7,6), (2,9,6),
        (3,4,2), (3,8,2), (5,12,2)],
    (7, 32, 21, 11, 8): [
        (-2,3,31), (-1,4,17), (-1,5,1), (1,6,25), (1,7,16), (2,5,13),
        (2,7,9), (3,8,23), (5,8,4)],
    (7, 42, 28, 13, 5): [
        (-3,4,2), (-2,3,18), (-2,5,2), (-1,4,11), (-1,5,3), (1,6,18),
        (1,7,10), (1,8,7), (2,5,2), (2,7,3), (3,8,6), (4,7,7), (5,8,13)]
}


def tags(k):
    return holes.TAGS[k] + ([(-2,5,1), (5,8,1), (7,12,1)] if k == 7 else [])


def terms(sites):
    """Normalized deficient pairs, once per possible root."""
    S = set(sites)
    result = {x: [] for x in sites}
    for x,y,z in combinations(sites, 3):
        g = gcd(y-x, z-y)
        if all(v in S for v in range(x,z+1,g)):
            continue
        for root,u,v in ((x,y,z), (y,x,z), (z,x,y)):
            a,b = sorted(((u-root)//g, (v-root)//g), key=abs)
            assert 0 < abs(a) < abs(b)
            result[root].append((a,b) if b > 0 else (-a,-b))
    return result.values()


@cache
def verify(k):
    chosen = [key for key in TABLE if key[0] == k]
    # Beyond this threshold the unmodified rooted estimate suffices.
    bound = max(max(p - a*(2*k-6)//b, q - a*(k-2)//b)
                for _,p,q,a,b in chosen)
    rows = prices.catalogue(prices.executable("shapes"), 79, k, bound)
    checked = 0
    for mask,f,d in rows:
        root_terms = terms(prices.points(mask))
        assert sum(map(len, root_terms)) == 3*f
        for pairs in root_terms:
            base = len(pairs) + sum(v*pairs.count((i,j)) for i,j,v in tags(k))
            for key in chosen:
                _,p,q,a,b = key
                bonus = sum(v*pairs.count((i,j)) for i,j,v in TABLE[key])
                assert (q if d == 1 else p)*b <= f*b + a*base + bonus
            checked += 1
    print("Supplementary weights", k, "cutoff", bound, "roots", checked)


@cache
def price(n, k, p, q, max_w):
    """Upper on sum (price - f) for a selected group through one site."""
    assert k in (6,7) and 0 <= max_w and k <= n <= 79
    verify(k)
    root = comb(n-1, 2) + sum(v*((n-1)//j) for _,j,v in tags(k))
    best = None
    for key, extra in TABLE.items():
        m, x, y, a, b = key
        if m != k:
            continue
        budget = a*root + sum(v*((n-1)//j) for _,j,v in extra)
        # Further increases either by the rooted bound on each row
        # or by a direct upper bound on the clipped sum.
        r = max(0, p-x, 2*(q-y))
        bill = budget//b + r*max_w//2
        # Use a common denominator to retain the fractional parts.
        den = (2*k-6)*(k-2)
        scale = max(0, (p-x)*(k-2), (q-y)*(2*k-6))
        bill = min(bill, (budget*den + b*root*scale)//(b*den))
        best = bill if best is None else min(best,bill)
    return best

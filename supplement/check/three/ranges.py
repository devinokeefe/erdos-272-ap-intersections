"""The two size thresholds and a single hull pivot.

No parameter is inferred from a previous run. Each test treats both
endpoints of an interval of ordinary counts inclusively. The integer
capacities here are also used at small orders before fixing sites.
"""
from functools import lru_cache
from itertools import accumulate
from math import comb, isqrt

from common import grids, root
from four.tariff import least
from large import profiles, labels, triples


def threshold(n):
    """First size of omitter dealt with by the large-omitter bound."""
    assert 28 <= n < 1000
    if n <= 30:
        return 10
    if n <= 54:
        return 14
    if n <= 64:
        return 15
    if n <= 74:
        return 16
    if n <= 79:
        return 17
    if n <= 133:
        return 18
    if n <= 151:
        return 22
    if n <= 249:
        return 28
    if n <= 379:
        return 30
    if n <= 450:
        return 32
    if n <= 575:
        return 34
    if n <= 675:
        return 48
    return (n+11)//12


def bound(n):
    return 1 + comb(n, 2) + (n-1)//4


def v(n, a, i=0):
    return a*(n-2-i) - comb(a, 2)


def sqrtup(k):
    return 0 if k <= 0 else isqrt(k-1)+1


def discount(b, f):
    return max(0, sqrtup(4*(f-b+1))-2)


def tri(t):
    return (t+1)*t//2 if t > 0 else 0


def rect(a, b, t):
    """Pairs 0<=x<a, 0<=y<b with x+y+1>=t."""
    return a*b-tri(t-1)+tri(t-a-1)+tri(t-b-1)-tri(t-a-b-1)


@lru_cache(200000)
def mode(t, e, f, s):
    """Largest stock at a fixed distance from the pivot.

    On a line of t sites, number the root a. A member containing
    the root ends at or beyond a+e. One missing the root starts
    not later than a+f and has at least s sites.
    """
    assert t >= 4 and e-1 <= f <= e and f >= 0 and s >= 4
    def income(a):
        b = t-e-a
        return rect(a+1, b, 4-e) + rect(f, b, s-e+f)
    # If the genuine line misses the root, all its members have size >=s.
    out = profiles.stock(t, s)
    if t <= e:
        return out
    lo, hi = 0, t-e-1
    while lo < hi:
        mid = (hi+lo)//2
        if income(mid) > income(mid+1):
            hi = mid
        else:
            lo = mid+1
    return max(out, income(lo))


@lru_cache(300)
def stocks(n, s):
    N = n-1
    rows = []
    divisors = sum(N//(3*x)-1 for x in range(1, N//3+1))
    for w in range(n):
        through = profiles.stock(n-w, max(1, 4-w))
        omit = rect(w, n-w, s)
        total = mode(n, w, w, s)
        other = sum(mode(N//d+1, (w+d-1)//d, w//d, s)
                    for d in range(2, 1+N//3))
        extra = N//4+divisors if w else 0
        rows.append((w, through, omit, total, other, extra))
    return rows


def coverage(f, w=0):
    if f == 0:
        return 0
    t = max(3, w, sqrtup(4*f)+w-2)
    return comb(t, 2) - (t+2-w)**2//4 + f


@lru_cache(160000)
def exceptions(n, w, p):
    """Upper bound for the nondivisor cases of the second payment."""
    def possible(u, h):
        return (w-u)*(n-h-w) + (2*u-w)*(h+u+1) >= p
    return sum(u-1 for u in range(w//2+1, min(w, (n-1)//2+1))
               if possible(u, 0) or possible(u, n-1-2*u))


@lru_cache(1500)
def positions(n, s, p):
    N = n-1
    base = v(n, s)
    missed = comb(n, 2) - coverage(p) - max(0, sqrtup(4*p)-2)
    out = []
    for w, through, omit, total, other, extra in stocks(n, s):
        if total < p:
            continue
        a = max(0, p-omit)
        b = max(0, p-through)
        free = comb(N, 2) - coverage(a, w)
        C = min(base-max(0, discount(2, a)-1), (free+3*N//4)//2)
        if 2*C > base+missed+extra:
            C = min(C, (base+missed+extra+exceptions(n, w, p))//2)
        out.append((C, other, total, discount(s, a), b, free))
    return out


@lru_cache(200)
def premiums(n):
    fees = [grids.rough(g, 2) for L in (n-1, (n-1)//2) for g in range(1, L+1)]
    return list(accumulate(sorted(fees, reverse=True), initial=0))


def clipped(n, length, k, i):
    e = premiums(n)
    return min(v(n, length, i)+e[length], ((n-1-i)*(n-2)+e[n-1])//(k-1))


@lru_cache(20000)
def inventory(n, p):
    return triples.upper(n, 4, p) if p else triples.nonap(n)


@lru_cache(10000)
def intrinsic(n, k):
    """Per-row prices at one and two or more deletions, then the correction."""
    two = least(k, 2)
    if k <= 5:
        return least(k, 1), two, 0
    one = min(two, triples.target(k-1))
    return one, two, triples.refund(n, k, one)


def single(n, p, s, k, precise):
    if k == 4:
        return 3*n*n
    j = profiles.cheap_label(n, 4, p, max(s, n//6+3), k)
    if precise:
        j = min(j, labels.upper(n, 4, p, s, k, 0, 1))
    return j


def screen(n, r, s, p, q, several, target, refine):
    """True if this interval is excluded. If several, omit from
    Z the crooked rows missing both common sites, together with
    all triples. The combined omission costs at most n-1.
    """
    assert 4 <= r <= s < n-2 and p <= q
    limit = target - (n-1 if several else 1)
    j = r-1 + int(several and r == s)
    a = 0 if several else r-1
    V = v(n, s)
    U = v(n, j, 1) + v(n, a, 2)
    gmax = profiles.nonunit_max(n, 4, r)
    needed = limit+1-q-gmax
    if V+U < needed:
        return True
    A = clipped(n, s, r, 0) + clipped(n, j, r, 1) + clipped(n, a, r, 2)
    Y = clipped(n, j, s, 1) + clipped(n, a, s, 2)
    U2 = U + premiums(n)[j] + premiums(n)[a]
    V2 = V + premiums(n)[s]
    Q = n-2 if r > 4 else 0
    d = 0 if several else discount(s+j+a, p)
    H = inventory(n, p)
    f, T, debit = intrinsic(n, r)
    e, L, loss = intrinsic(n, s)
    assert f <= e and T <= L and f <= T and e <= L
    k = min(r, 9)
    beta = sum(z*((n-1)//b) for _, b, z in root.EXTRA.get(k, ()))
    for precise in range(1+int(refine)):
        jr = single(n, p, s, r, precise)
        js = single(n, p, s, s, precise)
        Z = min(V+U-d,
                (V2+U2-d+jr+Q)//2,
                (A+jr)//2 + Q,
                (H+debit+(f-2)*Q)//f,
                (H+debit+(T-2)*Q+(T-f)*jr)//T)
        y = min(U, (Y+js)//2, (H+loss)//e, (H+loss+(L-e)*js)//L)
        if min(V+y, Z) < needed:
            return True

        for C, g, u, d0, b, free in positions(n, s, p):
            if r >= 5:
                C = min(C, (free+beta)//max(3, k-3)+Q)
            goal = limit+1-min(q, u)-min(g, gmax)
            if goal > min(Z, C+y):
                continue
            d1 = 0 if several else discount(j+a, b)
            C = min(C, (V2-d0+Q+jr)//2)
            end = min(Z, C+y, C+U-d1, C+(U2-d1+js)//2,
                      (V2-d0+min(U2-d1, Y)+jr+Q)//2,
                      (H+debit+loss+(f-2)*Q+(e-f)*C)//e,
                      (H+debit+loss+(T-2)*Q+(L-T)*C+(T-f)*jr+max(0, L-e-T+f)*js)//L)
            if goal <= end:
                break
        else:
            return True
    return False


def verify_group(first, n):
    """Adjoin unused sites at the right and use the smaller target."""
    target = bound(first)
    cap = max(threshold(i)-1 for i in range(first, n+1))
    count = 0
    for r in range(4, cap+1):
        P = profiles.ordinary_max(n, 4, r)
        for s in range(r, cap+1):
            for several in (False, True):
                work = [(0, P)]
                while work:
                    p, q = work.pop()
                    if screen(n, r, s, p, q, several, target, q-p <= P//8):
                        count += 1
                        continue
                    assert p < q, (first, n, r, s, p, several)
                    mid = (p+q)//2
                    work.extend(((p, mid), (mid+1, q)))
    return count


def check():
    first = 106
    for last, step in ((121, 1), (151, 2), (249, 3),
                       (299, 5), (349, 7), (450, 9),
                       (575, 10), (699, 15), (849, 19), (999, 24)):
        low = first
        groups = boxes = 0
        while first <= last:
            high = min(last, first+step-1)
            boxes += verify_group(first, high)
            groups += 1
            first = high+1
        print("Triple counts", low, last, groups, "groups,", boxes, "intervals", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    check()

"""Genuine-row coverage and the one-deletion correction.

The two prices u and v are nonnegative integers. All supporting lines
are checked exactly. SCALE is used to round coverage *downwards*.
"""
from functools import lru_cache
from fractions import Fraction
from itertools import combinations
from math import comb, gcd, lcm

if not __debug__:
    raise RuntimeError("Integer checks require assertions")

SCALE = 10**7


def nonap(n):
    """Number of triples that are not arithmetic."""
    return comb(n, 3) - (n-1)**2//4


def column(k):
    return max(0, k-1)**2//2


def delta(k):
    return column(k)-column(k-1)


@lru_cache(30000)
def fraction(H, q):
    """Column blocks on the grid of multiples of q."""
    return max((Fraction(column(i), nonap(q*i+1)-nonap(q*(i-1)+1))
                for i in range(3, (H-1)//q+1)), default=Fraction(0))


@lru_cache(30000)
def increments(H, D, d):
    """A lower bound credited once for every pair covered at this pitch."""
    assert 1 <= d <= D
    factors = sorted({e//gcd(e,d) for e in range(d+1,D+1)})
    factors = [q for q in factors if 3*q < H]
    minimal = [q for q in factors if all(q % p for p in factors if p < q)]
    initial = minimal[:6]
    alpha = Fraction(1)
    for q in minimal:
        alpha -= fraction(H, q)
    for t in combinations(initial, 3):
        alpha -= fraction(H, lcm(*t))
    if alpha < 0:
        return (0,)*H
    repeated = [lcm(*p) for p in combinations(initial, 2)]
    w = []
    for k in range(H):
        value = delta(k)*SCALE*alpha.numerator//alpha.denominator
        value += sum(delta((k+1)//q-1)*SCALE//(q*q) for q in repeated)
        w.append(value)
    assert w[0] == 0 and w == sorted(w)
    return tuple(w)


def support(w, t, r):
    """Maximum balanced-arm revenue bound at a scaled row price r."""
    H = len(w)
    prefix = [0]
    for span in range(1, H):
        reward = max(0, r-w[span]) if span >= t else 0
        prefix.append(prefix[-1]+reward)
    width = max(1, 4*t-5)
    short = 0
    if width < H:
        short = sum((s-1)*min(w[s], max(0, r-w[s+t])) for s in range(2,t))
    best = score = running = 0
    for h in range(1, H):
        a = (h+1)//2
        if h % 2:
            running += w[a]
        # Add the newly covered side pairs, axis row, and cross cells.
        score -= running
        if a >= t:
            score += r
        score += prefix[h] - prefix[a]
        if h == width:
            score -= short
        best = max(best, score)
    return best


@lru_cache(80000)
def ordinary(n, m, u):
    assert 2 <= m <= n and type(u) is int and u >= 0
    return support(increments(n, (n-1)//(m-1), 1), m-1, u*SCALE)


@lru_cache(30000)
def other(n, m, v):
    assert 2 <= m <= n and type(v) is int and v >= 0
    if v == 0:
        return 0
    D = (n-1)//(m-1)
    return sum(support(increments((n+d-1)//d, D, d), m-1, v*SCALE)
               for d in range(2,D+1))


def affine(n, m, u, v):
    """Upper bound on intrinsic triples + u*ordinary + v*nonunit."""
    return nonap(n)+(ordinary(n,m,u)+other(n,m,v))//SCALE


@lru_cache(12000)
def ordinary_only(n, m, u):
    return support(increments(n, 1, 1), m-1, u*SCALE)


def upper(n, m, p):
    """Use only ordinary intervals. p is their number or a lower bound."""
    assert 2 <= m <= n and 0 <= p
    def value(u):
        return ordinary_only(n,m,u)-p*u*SCALE
    # Any trial price gives a valid bound.
    lo, hi = 0, 2*n*n
    while lo < hi:
        mid = (lo+hi)//2
        if value(mid) <= value(mid+1):
            hi = mid
        else:
            lo = mid+1
    return nonap(n) + value(lo)//SCALE


@lru_cache(None)
def totients(k):
    return sum(gcd(i,j) == 1 for j in range(2,k+1) for i in range(1,j))


@lru_cache(30000)
def lost(k, t):
    # Pairs t <= i < j < t+k with gcd below t.
    return comb(k,2)-sum(totients((t+k-1)//g) for g in range(t,k))


@lru_cache(None)
def prime(p):
    return p >= 2 and all(p % a for a in range(2,p))


@lru_cache(None)
def sieve(k):
    # A uniform lower bound on the cost at defect one.
    return comb(k,2) - sum(comb((k+p-1)//p,2) for p in range(2,k)
                           if prime(p))


def target(k):
    return comb(k,2)-k//2


@lru_cache(40000)
def refund(n, m, C):
    """One joint correction on defect-one charges at all sizes >= m."""
    assert 4 <= m <= n and type(C) is int and C >= 0
    if C == 0:
        return 0
    lengths = [k for k in range(m-1,n) if sieve(k) < min(C,target(k))]
    total = 0
    for t in range(2, max(lengths,default=0)-1):
        # Group consecutive pitches with the same admissible lengths.
        last = best = 0
        for k in lengths:
            if k < t+2:
                continue
            end = (n-1)//(k+t-1)
            total += 4*t*(last-end)*best
            last = end
            best = max(best, min(C,target(k))-lost(k,t))
        total += 4*t*last*best
    return total

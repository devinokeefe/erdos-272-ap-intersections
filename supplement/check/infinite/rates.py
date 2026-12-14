"""Intrinsic triple prices. For 7 <= a <= 255 use the direct
sieve, arithmetic run count and the weighted rank bound.
For a >= 256 use the analytic estimate in the text.
"""
from functools import cache
from math import comb, gcd, isqrt

if not __debug__:
    raise RuntimeError("Enable assertions")


@cache
def primes(k):
    return tuple(p for p in range(2, k+1)
                 if all(p % a for a in range(2, isqrt(p)+1)))


def sieve(k):
    return comb(k, 2)-sum(comb(1+(k-1)//p, 2) for p in primes(k-1))


@cache
def run(k):
    return sum((k-x)*sum(gcd(i, x) == 1 for i in range(1, x)) for x in range(2, k))


@cache
def price(a, k):
    """Size a, longest progression k. An exact integer lower bound."""
    total = comb(a, 3)
    if k == 2:
        return total
    A = (a-1)**2//4
    F = run(k)
    best = max((a-k)*sieve(k), total-A*F//(k-2))
    if a <= 64 and best < 2*a*a:
        for h in range(2, min(a, 9)+1):
            D = (k-1)*h-a+1
            if D <= 0:
                continue
            mass = comb(h, 2)*a-comb(h+1, 3)
            v = max(0, max((D*run(u)-F*max(0,(u-1)*h-a+1)+u-3)//(u-2)
                           for u in range(3, k+1)))
            best = max(best, total-(v*A+F*mass)//D)
    return best


@cache
def rates():
    """Suffix minima for each required defect i in 1 through 5."""
    out = {256: tuple((19*i*256**2)//100 for i in range(1, 6))}
    for a in range(255, 6, -1):
        scores = [price(a, k) for k in range(2, a)]
        row = []
        for i in range(1, 6):
            direct = min(scores[:a-i-1])
            if a >= 30:
                assert 50*direct >= 9*i*a*a
            row.append(min(direct, out[a+1][i-1]))
        assert row[0] > 0 and row == sorted(row)
        out[a] = tuple(row)
    return out

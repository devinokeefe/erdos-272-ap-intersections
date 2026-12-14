"""Rational comparisons for the last row of the large-omitter table.
Verify the analytic constants, then the two regimes t <= n and t >= n.
"""
from fractions import Fraction as Q
from math import comb, factorial

if not __debug__:
    raise RuntimeError("Run without -O.")

HALF = Q(1, 2)
QUARTER = Q(1, 4)
ZETA = Q(129, 200)
TARIFF = Q(2, 5)
DEBIT = Q(1, 4)
BASE = 676
ARM = 26
ERROR = Q(11, 2)


def exp_lower(t):
    return sum(t**i / factorial(i) for i in range(16))


def constants():
    assert ARM*ARM == BASE
    assert sum(Q(1, d*d) for d in range(2, 101)) + Q(1, 100) < ZETA
    primes = [p for p in range(2, 256) if all(p % d for d in range(2, p))]
    assert sum(Q(1, p*p) for p in primes if p<=43) + Q(1, 86) < Q(46, 100)
    gaps = [p for p in primes if p>=7] + [6,8,9,10,15,25]
    assert sum(Q(1, d*d) for d in gaps if d<=43) + Q(1,86) < Q(14, 100)
    assert exp_lower(Q(6)) > 256
    assert Q(27, 100) - Q(7, 512) >= QUARTER
    assert Q(43, 100) - Q(7, 512) >= TARIFF * Q(257, 256)**2
    for k in range(16, 256):
        def pairs(d):
            return comb((k+d-1)//d, 2)
        basic = comb(k, 2)-sum(pairs(p) for p in primes)
        assert basic >= QUARTER*k*k
        if k >= 32:
            stronger = comb(k,2) - sum(pairs(d) for d in gaps)
            assert stronger >= TARIFF*(k+1)**2
    assert QUARTER*Q(32,33)**2 >= Q(7,12)*TARIFF
    assert 20*Q(5,12)/36 <= DEBIT
    print("Prime, logarithm and finite tariff checks passed.")


def phi(z, s):
    return HALF*max(0, z-s)**2 - QUARTER*max(0, z-2*s)**2


def nonunit(x, s):
    # For s>=1/16 the remaining Phi terms vanish.
    return ZETA*x*(1-x) + sum(phi((1-2*x)/d, s) for d in range(2, 16))


def stock(x, s):
    return x*(1-x) + phi(1-2*x, s)


def vcap(s):
    return min(QUARTER, s-HALF*s*s)


def pivot(y, s, v):
    p = QUARTER-v
    A = y-s-2*p
    D = 1-2*p
    if A <= 0:
        return QUARTER
    if A <= s*D:
        return QUARTER + A*A/(2*D)
    return QUARTER + (A+s)**2/(2*(D+1)) - HALF*s*s


def majorant(xlo, xhi, slo, shi):
    g = nonunit(xhi, slo)
    v = vcap(shi)
    j = min(v + stock(xhi, slo), pivot(1-xlo, slo, v))
    r = min(1, 1 / (TARIFF*BASE*slo*slo))
    return g+j+r*(QUARTER+v-j)


def large():
    goal = HALF-(ERROR+3+DEBIT+QUARTER)/BASE
    assert ZETA/4 + QUARTER + vcap(Q(1, 16)) < goal
    # Fixed rational rectangles cover x in [0,1/2] and sigma in [1/16,1].
    width = 224
    edge = [Q(i, width) for i in range(width+1)]
    worst = (0, 0, 0)
    boxes = 0
    for i in range(width//2):
        for j in range(width//16, width):
            bound = majorant(edge[i], edge[i+1], edge[j], edge[j+1])
            assert bound < goal, (i,j,bound,goal)
            worst = max(worst, (bound, i, j))
            boxes += 1
    print("Large regime:", boxes, "boxes. Maximum and indices:", worst, "threshold:", goal)


def small():
    for q, lo, error in [(ARM, Q(27,20), ERROR)]:
        assert q*lo > 35 and TARIFF*lo**2 < 1 < TARIFF*Q(8,5)**2
        assert exp_lower(error-Q(1, 3)) > Q(2*q*q+1, 9)
        upper = max(
            1/(6*TARIFF*x*x) + TARIFF**2*x**4/12 + x/q - x*x/(2*q*q)
            + ZETA/4 + (2+DEBIT+error+QUARTER)/(q*q)
            for x in (lo, Q(8, 5)))
        assert upper < HALF
        print("Small regime:", q*q, lo, "upper incl. rounding allowance:", upper)


if __name__ == '__main__':
    constants()
    small()
    large()

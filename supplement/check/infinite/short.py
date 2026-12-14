"""Size at least four and s < 27 sqrt(n)/20, for 1000 <= n < 14400.
Input data only prescribe group endpoints. All cardinality cutoffs
and all intervals of ordinary counts are determined at verification.
"""
from functools import cache, lru_cache
from itertools import accumulate
from math import comb, isqrt
from pathlib import Path
import sys

from rates import rates

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from large import near
from large.profiles import stock, genuine

if not __debug__:
    raise RuntimeError("Enable assertions")

LIMIT = 14400


def nonap(n):
    return comb(n, 3)-(n-1)**2//4


@lru_cache(16000)
def support(n, u):
    """Maximum in the ordinary support inequality over balanced arms."""
    value = best = u
    arm = [0]
    for g in range(1, min(n, u+5)):
        arm.append(arm[-1]+max(0, u-g+1+(g%2 == 0)))

    def prefix(i):
        return arm[min(i, len(arm)-1)]

    for span in range(1, min(n, 2*u+6)):
        k = (span+1)//2
        value += u+prefix(span)-prefix(k)-nonap(k+1)+nonap(k)
        best = max(value, best)
    return best


def uncovered(n, p):
    u = max(0, isqrt(4*p)-3)
    return nonap(n)+min(0, support(n, u)-u*p)


@cache
def corrections():
    """All rough grid corrections at once, by sieving divisors."""
    factors = [[] for _ in range(LIMIT)]
    divisors = [[] for _ in range(LIMIT)]
    phi = list(range(LIMIT))
    for k in range(2, LIMIT):
        prime = not factors[k]
        for i in range(k, LIMIT, k):
            if prime:
                factors[i].append(k)
                phi[i] -= phi[i]//k
            divisors[i].append(k)
    out = [[0]*LIMIT for _ in range(6)]
    for g in range(2, LIMIT):
        for b in divisors[g]:
            rho = factors[g].index(factors[b][0])
            eta = len(factors[b])-(factors[b][0] == factors[g][0])
            for q in range(2, 6):
                out[q][g] += max(0, q*(rho+2*eta)-phi[b])
    return out


def excess(n, q):
    values = corrections()[q][1:n]
    return list(accumulate(sorted(values+values[:(n-1)//2], reverse=True), initial=0))


def charge(n, r, s, costs):
    def first(t, i):
        return t*(n-i-2)-comb(t, 2)+costs[t]
    return first(s, 0)+sum(first(r-1, i) for i in range(1, r))


def group(lo, n):
    goal = 1+comb(lo-1, 2)+(lo-1)//4
    pmax = stock(n, 4)
    costs = [excess(n, q) for q in range(1, 6)]
    s = isqrt(729*n-1)//20
    assert 4 <= s <= 255 and 2*s+1 <= n
    intervals = calls = 0
    for r in range(4, s+1):
        # genuine(n, r) counts only pitches greater than one.
        G = min(genuine(n, 4), genuine(n, r)+comb(r, 3))
        W = [charge(n, r, s, row) for row in costs]
        p = 0
        while p <= pmax:
            intervals += 1
            c = W[0]
            if c+G+pmax > goal and r >= 7:
                fees = rates()[r]
                T = uncovered(n, p)
                count = extra = 0
                retained = max(0, p-pmax+stock(n, r))
                for j, price in enumerate(fees):
                    if j:
                        if r >= 2*j+2:
                            cap = near.cap(n, r, retained, j, n)[0]
                            calls += 1
                        else:
                            cap = W[0]
                        count += cap
                        extra += (price-fees[j-1])*cap
                    c = min(c, (W[j]+count+n*j)//(j+1), n+(T+extra)//price)
                    if c+G+pmax <= goal:
                        break
            last = min(pmax, goal-G-c)
            assert p <= last, (lo, n, r, p, last)
            p = last+1
    return intervals, calls


if __name__ == "__main__":
    start = 1000
    total = calls = 0
    ends = list(map(int, (here / "bands.txt").read_text(encoding="ascii").split()))
    for index, end in enumerate(ends, 1):
        assert start <= end < LIMIT
        count, work = group(start, end)
        total += count
        calls += work
        start = end+1
        if index % 20 == 0 or index == len(ends):
            print("Through", end, "groups", index, "intervals", total,
                  "near counts", calls, flush=True)
    assert start == LIMIT
    print("PASS finite short range")

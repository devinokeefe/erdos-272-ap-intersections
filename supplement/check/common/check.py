"""Small grid and ordinary-support estimates. Run with assertions enabled."""
from math import isqrt
import root
from grids import (base, boundary, cover, divisors, ideals, primes, sites,
                   support, totient)

if not __debug__:
    raise RuntimeError("Enable assertions")


def small():
    exceptional = []
    interests = 0
    for g in range(1, 39):
        assert support(39, g, 2) <= g-1
        for D in ideals(g):
            interests += 1
            assert sites(g, D).bit_count() == sum(totient(u) for u in D[1:])
            assert base(39, g, 1, D) <= 0
            if 2*g <= 38:
                assert base(39, g, 2, D, 2) <= 0
            value = base(39, g, 2, D)
            if value > 1:
                exceptional.append((g, D, value))
    assert exceptional == [(6, (1, 2, 3), 3)]
    # Uniform allowances for the simultaneous two-list estimate.
    for n in range(28, 40):
        for q in (1, 2):
            cap = 5+(n >= 37) if q == 1 else 7+(n >= 31)+2*(n >= 37)
            for gap in range(1, n):
                assert support(n, gap, q) <= min(cap, gap-1)
    for p in range(1, 40*40):
        h = isqrt(4*p-1)
        assert h*h//4 < p <= (h+1)**2//4
    print("Small grid ideals:", interests, "exception:", exceptional)


def retained():
    """A single progression of pitch 2 or 3 may support a pair."""
    count = 0
    for d in (2, 3):
        for g in range(2*d, 79, d):
            x = g // d
            # Include the chains having only one prime.
            families = set(ideals(g))
            families.update(divisors(j) for j in divisors(g) if len(primes(j)) <= 1)
            assert divisors(x) in families
            for D in families:
                if x not in D:
                    continue
                count += 1
                assert len(boundary(D)) + 2*sum(cover(D, u, x) for u in D) <= sum(
                    totient(b) for b in D if b != 1)
    print("Retained progression tests:", count)


if __name__ == "__main__":
    small()
    retained()
    root.check()
    print("PASS common")

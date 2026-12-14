"""Universal private-triple prices for an individual crooked set of integers."""
from math import comb, gcd
from functools import cache
import subprocess

if not __debug__:
    raise RuntimeError("Enable assertions")

# Exact size from 4 to 30, then one common tail.
# Column j-1 applies at deletion distance at least j.
PRICES = (
    (2, 4),
    (4, 7, 10),
    (6, 11, 14, 20),
    (11, 14, 21, 26, 35),
    (14, 24, 31, 32, 44),
    (19, 30, 44, 48, 52),
    (22, 44, 50, 64, 64),
    (31, 46, 72, 87, 90),
    (34, 70, 78, 108, 120),
    (45, 72, 114, 114, 157),
    (50, 96, 120, 154, 177),
    (57, 106, 160, 172, 219),
    (64, 128, 170, 228, 230),
    (79, 132, 212, 238, 292),
    (84, 174, 216, 302, 316),
    (101, 174, 278, 306, 399),
    (108, 212, 282, 392, 408),
    (119, 224, 348, 398, 515),
    (128, 258, 358, 490, 524),
    (149, 262, 420, 500, 555),
    (156, 316, 426, 594, 620),
    (175, 322, 510, 598, 737),
    (186, 366, 514, 716, 737),
    (203, 382, 596, 714, 737),
    (214, 432, 606, 749, 749),
    (241, 434, 700, 810, 810),
    (248, 510, 698, 755, 755),
    (175, 322, 510, 598, 737),
)


def native(s, j):
    assert s >= 4 and 1 <= j <= min(s - 2, 5)
    return PRICES[min(s, 31) - 4][j - 1]


@cache
def least(s, j):
    """Version with a size lower bound."""
    assert 1 <= j <= min(s - 2, 5)
    return min(native(t, j) for t in range(min(s, 31), 32))


@cache
def sieve(k):
    return comb(k, 2) - sum(comb((k + p - 1) // p, 2) for p in range(2, k)
                            if all(p % d for d in range(2, p)))


@cache
def f(t):
    return sum((t - j) * sum(gcd(j, i) == 1 for i in range(1, j))
               for j in range(2, t))


def direct(s, j):
    """Global bounds, without branching on new points."""
    k = s - j
    C = comb(s, 3)
    if k == 2:
        return C
    A = (s - 1) ** 2 // 4
    best = max((s - 1) * j - (s - 2), j * sieve(k), C - A * f(k) // (k - 2))
    for h in range(2, s + 1):
        base = sum((h - r) * (s - r) for r in range(1, h))
        den = (k - 1) * h - s + 1
        if den <= 0:
            continue
        # Integer cost per three-term AP, after scaling by den.
        weight = max([0] + [(f(t) * den - f(k) * max(0, (t - 1) * h - s + 1)
                             + t - 3) // (t - 2) for t in range(3, k + 1)])
        best = max(best, C - (base * f(k) + A * weight) // den)
    return best


def check(binary):
    assert len(PRICES) == 28
    assert all(9 * sieve(k) >= 2 * k * k for k in range(2, 128))
    assert all(18 * native(57, j) <= j * 57 ** 2 for j in range(1, 6))
    jobs = []
    for s in range(4, 57):
        row = PRICES[min(s, 31) - 4]
        assert tuple(sorted(row)) == row and len(row) == min(s - 2, 5)
        for j in range(1, s - 1):
            goal = native(s, min(j, 5))
            if direct(s, j) >= goal:
                continue
            assert s <= 30
            jobs.append(f"{s} {j} {goal}")
    report = subprocess.check_output([binary], text=True, input="\n".join(jobs) + "\n")
    count, global_dp, nodes = map(int, report.split())
    assert count == len(jobs)
    print("Intrinsic triples", count, "finite cases,", global_dp,
          "global tables,", nodes, "search nodes", flush=True)

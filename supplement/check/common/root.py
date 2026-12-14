"""Uniform weights for private pairs in a row containing zero.

For k from 5 to 9, EXTRA[k] contains triples (a,b,v). An exterior
pair proportional to (a,b) has extra weight v. The two tests below
cover connected rows of size k and the one-sided interval extensions
in the proof of the rooted inequality.
"""

from math import gcd
from itertools import combinations
from fractions import Fraction

if not __debug__:
    raise RuntimeError("Enable assertions")


EXTRA = {
    5: [(-2, 3, 1), (-1, 4, 1), (1, 4, 1), (1, 6, 2), (3, 4, 1)],
    6: [(-2, 3, 1), (-1, 4, 1), (1, 6, 2)],
    7: [(-1, 4, 1), (-2, 5, 1), (1, 6, 2), (1, 8, 1), (1, 10, 1), (1, 12, 1)],
    8: [
        (-1, 4, 2),
        (-2, 5, 1),
        (-2, 3, 1),
        (1, 6, 3),
        (1, 8, 2),
        (1, 9, 1),
        (1, 10, 2),
        (1, 12, 2),
    ],
    9: [
        (-3, 4, 2),
        (-2, 7, 2),
        (1, 6, 4),
        (1, 8, 2),
        (1, 9, 1),
        (1, 10, 3),
        (1, 12, 3),
        (1, 14, 1),
        (1, 18, 1),
    ],
}


def primitive(points):
    g = gcd(*points)
    row = tuple(sorted(t // g for t in points))
    return min(row, tuple(-t for t in row[::-1]))


def connected(limit):
    bins = [set() for _ in range(limit + 1)]
    bins[2].add((-1, 0))
    for k in range(2, limit):
        for row in bins[k]:
            for v in range(1, limit):
                scaled = {j * v for j in row}
                for a in row:
                    if a == 0:
                        continue
                    # The new site divided by the old one is u/v.
                    for u in range(v - limit + 1, limit):
                        if gcd(u, v) != 1 or a * u in scaled:
                            continue
                        add = range(min(0, u), max(u, v) + 1)
                        full = scaled.union(a * t for t in add)
                        if len(full) <= limit:
                            bins[len(full)].add(primitive(full))
    return bins


def deficient(row):
    for a, b in combinations(set(row) - {0}, 2):
        g = gcd(a, b)
        hull = range(min(0, a, b), max(0, a, b) + 1, g)
        if all(t in row for t in hull):
            continue
        if abs(a) > abs(b):
            a, b = b, a
        if b < 0:
            a, b = -a, -b
        yield a // g, b // g


def check():
    bins = connected(9)
    assert list(map(len, bins[2:])) == [1, 2, 4, 13, 45, 172, 673, 2759]
    for k in range(5, 10):
        rate = max(3, k - 3)
        extra = {(a, b): v for a, b, v in EXTRA[k]}
        assert len(extra) == len(EXTRA[k])
        assert all(0 < abs(a) < b and gcd(a, b) == 1 and v > 0 for a, b, v in EXTRA[k])
        # The total extra allowance at k=9 is at most (5/2)(n-1).
        if k == 9:
            assert sum(Fraction(v, b) for a, b, v in EXTRA[k]) <= Fraction(5, 2)
        rows = bins[k].copy()
        for z in range(k + 1, 8 * (rate - 1) ** 2 + 1):
            if sum(gcd(t, z) == 1 for t in range(1, z // 2 + 1)) >= rate:
                continue
            for A in range(max(k - 1, (z + 1) // 2), z - 1):
                rows.add(primitive([*range(A + 1), z]))
        short = 0
        for row in rows:
            if len({b - a for a, b in zip(row, row[1:])}) == 1:
                continue
            labels = list(deficient(row))
            if len(labels) < rate:
                short += 1
                assert sum(1 + extra.get(label, 0) for label in labels) >= rate, (
                    k,
                    row,
                    labels,
                )
        assert short == (9, 3, 8, 10, 18)[k - 5]
        print(k, "connected", len(bins[k]), "needing extra weights", short)


if __name__ == "__main__":
    check()

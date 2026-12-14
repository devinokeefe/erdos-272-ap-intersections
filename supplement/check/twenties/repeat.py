"""Short enumeration bounds for the quartet argument."""

from functools import lru_cache
from itertools import combinations, combinations_with_replacement
from math import gcd

from board import Board, bits, mask


def local_count():
    # Exclude 21 linear quartets with site degrees <=13, pair degrees <=4.
    f = (0, 0, 0, 2, 3, 3, 4, 4, 4, 6, 6, 7, 7, 7)
    margins = []
    for d in combinations_with_replacement(range(1, 14), 4):
        q0 = sum(d) - 3
        if q0 < 21:
            continue
        w = [i * f[i] for i in d]
        square = sum(f[i] for i in d) ** 2
        initial = sum(i * f[i] ** 2 for i in d) + 2 * sum(a * b for a, b in combinations(w, 2))
        drops = [
            24 * a * b // (r * (r + 1)) - 12 * square
            for a, b in combinations(w, 2)
            for r in [1, 2, 3]
        ]
        decrease = sum(sorted((x for x in drops if x > 0), reverse=True)[: q0 - 21])
        margins.append(12 * (initial - q0 * square) - decrease)
    assert len(margins) == 1275 and min(margins) == 912
    print("quartet degrees", len(margins), "least margin", min(margins))


def short_pairs():
    # Normalize the two fixed sites to 0 and 6.
    base = {0, 6}
    letters = set()
    for size in (3, 4):
        for a, b in combinations(range(size), 2):
            step = 6 // (b - a)
            assert step * (b - a) == 6
            letters.update((j - a) * step for j in range(size))
    letters -= base
    assert len(letters) == 9

    def closed(s):
        for x in s:
            step = gcd(6, x)
            if not set(range(min(x, 0), max(x, 6) + 1, step)) <= base | s:
                return False
        return True

    def incompatible(t, u):
        y = sorted(base | (t & u))
        return any(a - b != b - c for a, b, c in zip(y, y[1:], y[2:]))

    sets = [
        set(v) for size in (2, 3) for v in combinations(sorted(letters), size) if closed(set(v))
    ]

    @lru_cache(None)
    def count(ids):
        if not ids:
            return 0
        i, tail = ids[0], ids[1:]
        keep = tuple(j for j in tail if not incompatible(sets[i], sets[j]))
        return max(count(tail), 1 + count(keep))

    excess = max(
        count(tuple(i for i, t in enumerate(sets) if t <= set(A))) - len(A)
        for size in range(10)
        for A in combinations(sorted(letters), size)
        if closed(set(A))
    )
    assert len(sets) == 21 and excess == 5
    print("small complements of a pair", len(sets), "maximum excess", excess)


def label_pair():
    """Largest omitted gain with two prescribed labels on at most 27 sites."""
    B = Board(27)
    board = B.N - 1

    def subsets(S, k):
        return map(mask, combinations(bits(S), k))

    # Every omitted row misses the support, so the weights are all one.
    @lru_cache(None)
    def gain(R):
        price = 5 if R.bit_count() == 4 else 14
        return price - sum(1 for _ in B.intrinsic(R))

    @lru_cache(None)
    def best(rows):
        if not rows:
            return 0
        first = rows[0]
        keep = tuple(s for s in rows[1:] if first & s in B.legal)
        return max(best(rows[1:]), gain(first) + best(keep))

    maximum = 0
    for P in subsets(board, 2):
        available = board ^ P
        possible = mask(i for i in bits(available)
                        if B.hull[P | 1 << i].bit_count() <= 4)
        assert possible.bit_count() <= 9
        rich = {
            D | 1 << i
            for D in subsets(possible, 2)
            for i in bits(available ^ D)
            if gain(P | D | 1 << i) > 8
        }
        S = possible
        while True:
            # A label repeated in two rows forces its hull with P in both.
            def closed(U):
                return all(not B.hull[P | 1 << i] & ~(P | U) for i in bits(U & S))

            if closed(S):
                rows = tuple(P | U for k in (2, 3) for U in subsets(S, k) if closed(U))
                value = best(rows) + 8 * (22 - S.bit_count())
                extra = {}
                for U in rich:
                    z = U & ~S
                    if z.bit_count() == 1 and closed(U):
                        extra[z] = max(extra.get(z, 0), gain(P | U) - 8)
                maximum = max(maximum, value + sum(extra.values()))
            if not S:
                break
            S = (S - 1) & possible
    assert maximum <= 257
    print("two labels, largest omitted gain", maximum)


def verify():
    local_count()
    short_pairs()
    label_pair()


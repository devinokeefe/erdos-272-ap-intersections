"""Small-board tariffs, weighted intersection bound and the longer rows."""

from fractions import Fraction
from math import comb
from occupancy import Board, HERE, records, bits, check_dual


def entry_table(board, kind):
    """Return the integer gain table and the grid denominator."""
    n = board.n
    if n <= 23:
        return board.entries(4, lambda R, f: 3 if R.bit_count() == 4 else 9, 9), 1
    if n <= 27:
        if kind == 4:
            u, v = (17, 5) if n < 26 else (21, 6)
        elif n == 26:
            u, v = 0, 0
        else:
            u, v = 8, 0

        def short_price(R, f):
            if R.bit_count() == 4:
                return 16 * 3
            if R.bit_count() > 5 or R in board.ap:
                return 16 * 15
            if any(R ^ x in board.fours for x in bits(R)):
                return 16 * 12 + u
            # Here the only nonintrinsic triples are the AP triples.
            return 16 * 9 + v * max(0, 9 - f)

        grid = 16 if kind == 4 else 2
        return board.entries(kind, lambda R, f: short_price(R, f) * grid // 16,
                             15, grid), grid
    return board.long_rows(14 if n <= 34 else 15 if n <= 38 else 21), 1


def moment(n):
    """Total discount of the crooked four- and five-sets, in whole price units.

    The paired fractions below are the slope and intercept of an upper line
    for the price discount per weight unit in terms of the local loss.
    """
    D = n - 2
    qmax = 0 if n == 27 else D
    u, v, slope, intercept, cap = {
        24: (17, 5, Fraction(19, 50), Fraction(2861, 50), 579),
        25: (17, 5, Fraction(19, 56), Fraction(388, 7), 604),
        26: (21, 6, Fraction(7, 18), Fraction(337, 6), 578),
        27: (8, 0, Fraction(4, 17), Fraction(992, 17), 841),
    }[n]
    assert slope > 0
    tests = [(3 * D + 3, 48 - u)]
    if qmax:
        tests.append((21, 48))
    tests.extend((12 + 8 * t, 48 - Fraction(v * max(0, t - 1), 2))
                 for t in range(5))
    assert all(d + slope * e <= intercept for e, d in tests)
    # h > 9D.  Each site then has degree <= 5D.
    A = 5 * D
    L = 2 * (A - 5) - 5 * D
    K = Fraction(A ** 2, 2 * D)
    assert L > 0
    for h in range(9 * D + 1, n * A // 4 + 1):
        R = ((K * h - 40 * D) ** 2 / (4 * L)
             + 25 * (n * (n + 4) * D + 9 * qmax)
             + 100 * D * qmax
             + (A ** 2 - 250 * D - 625) * h)
        lower = h * h - R / K - D * (D - 10)
        if lower <= (3 * D + 3) * h:
            assert intercept * h - slope * lower <= 16 * cap
    return cap


def check_short(n, b, D, gains):
    """Check the arithmetic at 20..27, including the stronger pair reserve."""
    B = b.B
    if n <= 23:
        Q = (48, 41, 32, 21)[n - 20]
        assert n - 2 <= Q
        assert D + gains[4] + 6 * Q < 9 * (B + 1)
        assert D + gains[4] < 9 * B
        return
    cap = moment(n)
    if n == 27:
        assert D + gains[5] + max(cap, 27 * (n - 2)) < 15 * B
        return
    low = 27 * (n - 2)
    # For 24 and 25, a larger but simpler budget works in both ranges.
    Q = {24: 22, 25: 19, 26: 19}[n]
    for q in range(n - 1):
        for g in range(q + 1):
            if q > Q and g > 6:
                continue
            maximum = B if q else B - 1
            assert D + gains[4] + cap + 9 * q + 3 * g < 15 * (maximum + 1)
            if n < 26:
                assert D + gains[4] + low + 9 * q + 3 * g < 15 * (maximum + 1)
            else:
                assert D + gains[5] + low + 12 * q + 3 * g < 15 * (maximum + 1)


LONG = {28: 1381, 29: 1558, 30: 1698, 31: 1896, 32: 1640, 33: 1793,
        34: 1756, 35: 2273, 36: 2208, 37: 2151, 38: 2517, 49: 5213}


def check():
    for n in (*range(20, 28), *LONG):
        b = Board(n)
        costs = b.costs()
        D = sum(costs.values())
        assert D == comb(n, 3) - (n - 1) ** 2 // 4
        kinds = (4, 5) if n == 26 else (4,) if n < 26 else (5,) if n == 27 else (6,)
        certs = list(records(HERE / f'rows{n}.xz'))
        assert {r[0] for r in certs} == set(kinds)
        gains = {}
        for kind in kinds:
            entries, grid = entry_table(b, kind)
            covered = set()
            upper = []
            for cert in certs:
                if cert[0] != kind:
                    continue
                num, den = check_dual(b, cert, entries, costs, denominator=grid)
                upper.append(Fraction(num, den))
                covered.update(range(cert[2], cert[3] + 1))
            assert set(range((n + 1) // 2)) <= covered
            gains[kind] = max(upper)
        if n <= 27:
            check_short(n, b, D, gains)
        else:
            assert gains[6] < LONG[n] + 1
            if 34 <= n <= 38:
                p = 14 if n <= 34 else 15
                e = b.B + int(n >= 37) - (D + LONG[n]) // p
                assert e == [37, 36, 37, 38, 7][n - 34]
        print('Tariffs', n, 'triples', D, 'integer gains',
              [int(g) for g in gains.values()], flush=True)

"""Activated triples and nonnegative combinations of the occupancy inequalities.

All sites, rows and APs are bit sets. A variable label is a positive row mask,
the negative of an AP mask for activation, or 2**n + i for residue i.
"""
from collections import Counter
from functools import cache
from itertools import combinations
from math import comb, gcd, lcm
from pathlib import Path
import lzma

HERE = Path(__file__).resolve().parent


def bits(mask):
    """Iterate single-bit masks in increasing site order."""
    while mask:
        z = mask & -mask
        yield z
        mask -= z


def reaches(row, low, high):
    """The integer span of row meets the pivot interval [low, high]."""
    return row.bit_length() > low and (row & -row) <= 1 << high


class Board:
    def __init__(self, n):
        self.n = n
        self.cut = 1 << n
        self.sites = [1 << i for i in range(n)]
        self.B = 1 + comb(n, 2) + (n - 1) // 4
        self.ap = {}
        for i in range(n):
            for d in range(1, n):
                H = 0
                for y in self.sites[i::d]:
                    H |= y
                    self.ap[H] = d
        self.fours = {H for H in self.ap if H.bit_count() == 4}
        self.fives = {H for H in self.ap if H.bit_count() == 5}
        self.hull = {}
        for i, j, k in combinations(range(n), 3):
            d = gcd(j - i, k - i)
            T = (1 << i) | (1 << j) | (1 << k)
            self.hull[T] = sum(1 << x for x in range(i, k + 1, d))

    def reflect(self, row):
        return sum(self.cut >> x.bit_length() for x in bits(row))

    def costs(self, weight=lambda t: 1):
        """Assign the cost of each non-AP triple to its least AP hull."""
        out = {H: 0 for H in self.ap if H.bit_count() >= 4}
        for t, H in self.hull.items():
            if t != H:
                out[H] += weight(t)
        return out

    def private(self, row):
        return tuple(t for t in map(sum, combinations(bits(row), 3))
                     if self.hull[t] & ~row)

    def shapes(self, minimum, bound):
        """All rows up to translation with fewer than bound intrinsic triples.

        New sites are added in increasing order. A hole in a previous
        triple's hull is to the left of the new site and stays a hole.
        """
        def extend(mask, cost):
            if mask.bit_count() >= minimum:
                yield mask, cost
            for z in self.sites[mask.bit_length():]:
                row = mask | z
                value = cost
                for x, y in combinations(bits(mask), 2):
                    if self.hull[x | y | z] & ~row:
                        value += 1
                        if value == bound:
                            break
                if value < bound:
                    yield from extend(row, value)
        yield from extend(1, 0)

    def entries(self, minimum, price, bound, scale=1):
        """Compute all positive entries of a tariff in multiples of 1/scale.

        'price' must be invariant under translation and at most scale*bound.
        """
        gains = {}
        for S, f in self.shapes(minimum, bound):
            g = price(S, f) - scale * f
            if g > 0:
                for j in range(self.n + 1 - S.bit_length()):
                    gains[S << j] = g
        return gains

    def long_rows(self, price):
        if self.n != 49:
            return self.entries(6, lambda row, f: price, price)
        assert price == 21
        # This application prices only rows at distance at most one.
        gains = {}
        for H in self.ap:
            s = H.bit_count()
            if s >= 7:
                gains[H] = price
            if s >= 6:
                for x in bits(self.cut - 1 - H):
                    row = H | x
                    g = price - len(self.private(row))
                    if g > 0:
                        gains[row] = g
        return gains


def records(path):
    """Decode an xz-compressed list of dual certificates.

    Each natural number is in base 128, low digit first, high bit meaning
    'more'. A list of variable indices has count, first index, differences.
    The meaning of an index is fixed by the reconstructed inventory.
    """
    stream = iter(lzma.decompress(path.read_bytes()))

    def integer(b=None):
        if b is None:
            b = next(stream)
        value = b & 127
        shift = 7
        while b >= 128:
            b = next(stream)
            value += (b & 127) << shift
            shift += 7
        return value

    def indices():
        value = 0
        output = []
        for _ in range(integer()):
            value += integer()
            output.append(value)
        return output

    for b in stream:
        tag = integer(b)
        key, lo, hi, p, q, extra, scale, count = (integer() for _ in range(8))
        dual = []
        for _ in range(count):
            mul, kind = integer(), integer()
            if kind <= 2:
                dual.append((mul, kind, indices(), indices()))
            elif kind == 3:
                dual.append((mul, kind, [], []))
            else:
                assert kind == 4
                dual.append((mul, kind, [integer()], []))
        yield (tag, key, lo, hi, p, q, extra, scale, dual)
    print("Certificate", path.name, flush=True)


def check_dual(board, cert, entries, costs, *, denominator=1, support=0,
               maximal=False, singles=()):
    """Verify one certificate. Returns the numerator and denominator of the bound.

    entries[R] / denominator is the gain of R. costs[H] is the unscaled
    negative charge for activating H. The caller justifies their selection
    and the hypotheses on any specified four-term support or singletons.
    """
    _, _, a, b, _, _, _, scale, dual = cert
    assert 0 <= a <= b < board.n and denominator > 0
    assert scale > 0 and scale % denominator == 0
    AP, cut = board.ap, board.cut
    rows = {R: g for R, g in entries.items() if reaches(R, a, b)}
    period = lcm(*(AP[R] for R in rows if R in AP))
    residual = {R: g * (scale // denominator) for R, g in rows.items()}
    residual.update({-H: -w * scale for H, w in costs.items()})
    residual.update({cut + j: 0 for j in range(period)})
    variables = sorted(residual)
    if support:
        assert support in board.fours
        all_owners = {support | x for x in bits((cut - 1) ^ support)}
        assert all_owners <= entries.keys()
        owners = sorted(all_owners & rows.keys())

    def incompatible(x, y):
        T = abs(x) & abs(y)
        if x < 0 or y < 0:
            # A positive row and an active AP cannot share a non-AP.
            return max(x, y) > 0 and T and T not in AP
        if T not in AP:
            return True
        if support and not support & (x | y) and T.bit_count() < 2:
            return True
        return T in singles and x.bit_count() == y.bit_count() == 5

    def implication(U, V):
        assert U
        z = U[0]
        if len(V) == 1 and V[0] < 0:
            H = -V[0]
            assert len(U) == len(set(U))
            assert all(t < cut and abs(t) & H == H for t in U)
            assert all(incompatible(x, y) for x, y in combinations(U, 2))
        elif maximal and V == owners:
            assert len(U) == len(set(U))
            common = cut - 1
            for R in U:
                assert R in rows and R.bit_count() == 5
                common &= R
            assert any(H & common == H for H in board.fours)
        else:
            assert support and z in rows
            possible = [R for R in owners if R == z or R & z in AP]
            assert ((U == [z] and not V and len(possible) < 2) or
                    (U == [z, z] and V == possible))

    paid = 0
    for mul, kind, left, right in dual:
        assert mul > 0
        U = [variables[i] for i in left]
        V = [variables[i] for i in right]
        if kind == 0:
            implication(U, V)
        elif kind == 1:
            assert not V and len(set(U)) == len(U)
            assert all(i < cut for i in U)
            assert all(incompatible(x, y) for x, y in combinations(U, 2))
            paid += mul
        elif kind == 2:
            assert support and not U and V == owners
            paid -= 2 * mul
        elif kind == 3:
            # At most one simultaneous phase.
            U = range(cut, cut + period)
            paid += mul
        else:
            # An actual progression forces its phase.
            assert kind == 4
            R, = U
            assert R in rows and R in AP
            d = AP[R]
            V = range(cut + (R.bit_length() - 1) % d, cut + period, d)
        for i in U:
            residual[i] -= mul
        for i in V:
            residual[i] += mul
    return paid + sum(t for t in residual.values() if t > 0), scale

"""Quintuple certificates, 28 through 33 sites.

The only imported counting bound is the 36-site noncentred bound 104.
"""
from collections import defaultdict
from functools import cache
from itertools import combinations
from math import comb
from occupancy import Board, HERE, bits, reaches, records, check_dual


def pair_cap(n, c):
    # An exterior site not completing the pair, or two completions.
    return ((n - 2 - c + comb(c, 2)) // 2 if c else (n - 2) // 3)


class Trial(Board):
    def __init__(self, n):
        super().__init__(n)
        self.target = self.B
        self.reps = {H for H in self.fours if H <= self.reflect(H)}
        self.edge = {H for H in self.fours
                     if self.at_edge(H) or self.at_edge(self.reflect(H))}
        self.common = []
        for x in self.sites:
            total = 0
            for y in self.sites:
                if y == x:
                    continue
                c = sum((x | y | z) in self.ap for z in self.sites if z not in (x, y))
                total += pair_cap(n, c)
            self.common.append(total // 4)
        self.C = max(self.common)
        assert self.C == (82, 91, 95, 105, 110, 120)[n - 28]
        if n == 33:
            assert all(15 <= x <= 17 for x in range(n) if self.common[x] >= 118)

    def at_edge(self, H):
        d = self.ap[H]
        start = (H & -H).bit_length() - 1
        if self.n <= 31:
            starts = [(5, 2, 0), (5, 2, 0), (6, 3, 1), (7, 4, 2)]
            return d <= 3 and start < starts[self.n - 28][d - 1]
        return H.bit_length() <= 12

    def global_tests(self):
        n = self.n
        p = 14
        q = 7 if n == 29 else 8
        centers = (15, 16) if n == 33 else ()
        normal = {}
        centered = {i: {} for i in centers}
        for S, f in self.shapes(5, p):
            s = S.bit_count()
            if s == 5 and (n == 28 or f >= q):
                continue
            gain = (q if s == 5 else p) - f
            for j in range(n + 1 - S.bit_length()):
                R = S << j
                normal[R] = gain
                for i in centers:
                    if s > 7 or R & (1 << i):
                        centered[i][R] = gain
        return normal, centered

    @cache
    def rooted(self, x):
        """Potential positive rows paid on triples meeting a four-set at x."""
        order = [i for i in self.sites[::-1] if i < x] + [i for i in self.sites if i > x]
        found = []

        def extend(R, start, cost):
            if R.bit_count() >= 5:
                found.append((R, self.private(R)))
            for i in range(start, len(order)):
                z = order[i]
                enlarged = R | z
                amount = cost
                for y in bits(R ^ x):
                    if self.hull[x | y | z] & ~enlarged:
                        amount += 1
                        if amount == 5:
                            break
                if amount < 5:
                    extend(enlarged, i + 1, amount)
        extend(x, 0, 0)
        return found

    def first_test(self, F):
        rows = {R: 5 for R in self.ap if not R & F and R.bit_count() >= 5}
        for x in bits(F):
            for R, intrinsic in self.rooted(x):
                if R & F not in self.ap or R & F & (x - 1):
                    continue
                gain = 5 - sum(bool(T & F) for T in intrinsic)
                if gain > 0:
                    rows[R] = gain
        for x in bits((self.cut - 1) ^ F):
            rows[F | x] = 5 - sum(bool(T & F) for T in self.private(F | x))
        return rows

    def second_tests(self):
        """Precompute positive entries, classified by the row tariff.

        Classes 0, 1, 2 have prices p, q, 14 respectively.
        """
        price = 23
        bundles = {F: [] for F in self.reps & self.edge}
        special = {H | x for H in self.edge for x in self.sites if not x & H}
        for S, f in self.shapes(5, price):
            five = S.bit_count() == 5
            if five and f >= 9:
                continue
            if f >= 14 and 3 * f - 2 * comb(S.bit_count() - 1, 3) >= price:
                continue
            intrinsic = self.private(S)
            for j in range(self.n + 1 - S.bit_length()):
                R = S << j
                for F, data in bundles.items():
                    fee = f
                    if R & F:
                        if R & F not in self.ap:
                            continue
                        shifted = F >> j
                        for T in intrinsic:
                            if fee >= price:
                                break
                            if T & shifted:
                                fee += 2
                        if fee >= price:
                            continue
                        if five and R not in special:
                            if fee >= 19:
                                continue
                            kind = 1
                        else:
                            kind = 0
                    elif five or f >= 14:
                        continue
                    else:
                        kind = 2 if f else 0
                    data.append((R, kind, fee))
        return bundles

    def omitted(self, F, a, b, p, q):
        """Price not covered by the shared allowance for 104 quintuples."""
        n, gap = self.n, p - q
        value = max(4 * p, gap * (self.C - 104))
        premiums = defaultdict(list)
        for R in self.fives:
            if R & F or not reaches(R, a, b):
                continue
            regular = not any(H & R == H for H in self.edge)
            for k in (2, 3):
                extra = k * (p - 10) - (k - 1) * gap * regular
                for P in map(sum, combinations(bits(R), k)):
                    if k == 2 or P in self.ap:
                        premiums[P].append((R, extra))

        def best(choices):
            if not choices:
                return 0
            (R, w), *rest = choices
            keep = [(S, v) for S, v in rest
                    if (R & S) not in self.fours or (R & S) in self.edge]
            with_first = w + best(keep)
            if len(keep) == len(rest):
                return with_first
            return max(with_first, best(rest))

        for k, count in [(2, (n + 1) // 2), (3, (n - 3) // 2)]:
            extra = max((best(L) for P, L in premiums.items() if P.bit_count() == k),
                        default=0)
            value = max(value, ((10 * k - gap) * count + extra) // k)
        return value

    def check(self):
        n = self.n
        normal, centered = self.global_tests()
        bundles = self.second_tests()
        coverage = defaultdict(set)
        counts = [0] * 4
        margins = [None] * 4
        first = None
        rules = 0
        for cert in records(HERE / f'prices{n}.xz'):
            tag, key, a, b, p, q, extra, _, dual = cert
            assert tag in range(4)
            rules += len(dual)
            counts[tag] += 1
            F, singles, maximal = 0, set(), False
            costs = self.costs()
            if tag == 0:
                assert key == 0
                p = 14
                entries = normal
                if n == 28:
                    genuine = sum(min(5, (n - 1) // d - 3)
                                  for d in range(1, (n - 1) // 4 + 1))
                    allowance = 10 * 104 + 4 * genuine
                else:
                    h = 117 if n == 33 else max(104, self.C)
                    allowance = (p - (7 if n == 29 else 8)) * h
                    singles = self.fours
            elif tag == 1:
                entries = centered[key]
                p = 14
                singles = self.fours
                allowance = (p - 8) * self.C
            elif tag == 2:
                assert key in self.reps
                F, p = key, 5
                if first != F:
                    first = F
                    simple = self.first_test(F)
                entries = simple
                costs = self.costs(lambda T: int(bool(T & F)))
                allowance = 5 * (n - 7)
            else:
                assert key in self.reps and key in self.edge
                F, singles, maximal = key, self.fours - self.edge, True
                assert p == 23
                assert q in (18, 19)
                assert extra == 0
                prices = p, q, 14
                entries = {R: prices[j] - fee for R, j, fee in bundles[F]
                           if prices[j] > fee}
                costs = self.costs(lambda T: 3 if T & F else 1)
                V = self.omitted(F, a, b, p, q)
                allowance = 104 * (p - q) + (p - 14) * (n - 7) + V

            gain, denominator = check_dual(self, cert, entries, costs, support=F,
                                           singles=singles, maximal=maximal)
            margin = p * self.target - sum(costs.values()) - gain // denominator - allowance
            assert margin > 0, (n, cert[:8], margin)
            margins[tag] = min(margins[tag] or margin, margin)
            coverage[min(tag, 2), key].update(range(a, b + 1))

        full = set(range(n))
        assert set(range((n + 1) // 2)) <= coverage[0, 0]
        for i in centered:
            assert coverage[1, i] == full
        for F in self.reps:
            covered = coverage[2, F]
            if self.reflect(F) == F:
                covered = covered | {n - 1 - i for i in covered}
            assert covered == full
        self.rooted.cache_clear()
        print('Quintuples', n, 'supports', len(self.reps), 'bands', counts,
              'rules', rules, 'margins', margins, flush=True)


def check():
    for n in range(28, 34):
        Trial(n).check()

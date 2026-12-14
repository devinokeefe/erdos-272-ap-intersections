"""The two overlapping triples. Catalogue and ordinary row costs."""

from collections import Counter
from functools import lru_cache
from itertools import combinations, product

from board import bits, mask
from occupy import Occupation


def edge_cut(R, c, edges):
    # A disconnected graph has minimum cut zero.
    if len(edges) < R.bit_count() - 2:
        return 0
    left = list(bits(R ^ c))
    return min(
        sum((S & e).bit_count() == 1 for e in edges)
        for j in range(1, 1 + len(left) // 2)
        for S in map(mask, combinations(left, j))
    )


class Contacts:
    def __init__(self, B, marked):
        self.B = B
        self.width = Occupation(B)
        self.genuine = [R for R in B.legal if R.bit_count() >= 4]
        self.cuts = lru_cache(None)(self._cuts)
        self.catalog = lru_cache(None)(self._catalog)
        self.pairs = lru_cache(None)(self._pairs)
        assert marked.lim >= 5
        self.low = marked.low

    def _cuts(self, c, p):
        B = self.B
        if B.reflect(c) < c:
            return self.cuts(B.reflect(c), p)
        assert p in (8, 10)
        cost = Counter()
        for J in B.legal:
            if J & c or J.bit_count() not in (3, 4, 5):
                continue
            edges = [t ^ c for t in B.intrinsic(J | c) if t & c]
            b = len(edges)
            if 2 * b >= p:
                continue
            e = edge_cut(J | c, c, edges)
            if p == 10:
                e = min(e, 5 - b)
            if e:
                for k in (4, 5):
                    if k >= J.bit_count():
                        for rest in combinations(bits((B.N - 1) ^ c ^ J), k - J.bit_count()):
                            cost[J | mask(rest)] += e
        sites = tuple(bits((B.N - 1) ^ c))
        # For a cut use its non-AP link degrees to the opposite side.
        adj = {
            i: sum(1 << j for j in sites if j != i and c | 1 << i | 1 << j not in B.legal)
            for i in sites
        }
        values = {}
        for k in (4, 5):
            values[k] = []
            for S in combinations(sites, k):
                omitter = mask(S)
                values[k].append(
                    cost[omitter] + sum((adj[i] & ~omitter).bit_count() for i in S)
                )
        return values

    def surcharge(self, c, p, branch):
        if p < 8:
            return 0
        n = self.B.n
        cuts = self.cuts(c, p)
        if n <= 22:
            j = {20: 29, 21: 29, 22: 25}[n]
            worst = sorted(cuts[4] + cuts[5], reverse=True)[j - 1]
        else:
            assert n == 23
            quart = max(cuts[4])
            quint = sorted(cuts[5], reverse=True)[22]
            worst = quart if branch == 1 else quint if branch == 2 else max(quart, quint)
        return (1 if p == 8 else 2) * worst

    def _catalog(self, c):
        # These rows have at most four intrinsic triples through c.
        entries = []
        for R, b in self.low[c.bit_length() - 1].items():
            if b <= 4:
                ts = tuple(self.B.intrinsic(R))
                edges = [t ^ c for t in ts if t & c]
                assert len(edges) == b
                entries.append((R, b, edge_cut(R, c, edges), tuple(t for t in ts if not t & c)))
        return entries

    def _pairs(self, P):
        # All members of size >=4 through P with at most one intrinsic
        # triple through P, recording that triple or zero if none. A row
        # with no such triple is itself a union W. For one such triple,
        # W contains every site of the row except its single private site.
        result = {}
        for W in self.width.unions(P):
            for i in self.B.X:
                x = 1 << i
                R = W | x
                if R.bit_count() < 4:
                    continue
                t = P | x
                result[R] = 0 if R == W or not self.B.hull[t] & ~R else t
        return result

    def objective(self, T, U, p, branch):
        B, c = self.B, T & U
        assert p in (2, 6, 8, 10)
        alpha = 1 if p == 2 else 2
        beta = {2: 0, 6: 0, 8: 1, 10: 2}[p]
        debit = B.weights(lambda t: alpha if t & c else p // 2 if t & T and t & U else 0)
        debit = +debit  # retain only positive entries
        special = {A | 1 << i for A in (T, U) for i in bits((B.N - 1) ^ A)}
        score = {}
        for R, b, e, away in self.catalog(c):
            if alpha * b >= p and R not in special:
                continue
            if p == 10:
                e = min(e, 5 - b)
            value = p - alpha * b - beta * e
            if R & (T ^ c) and R & (U ^ c):
                value -= (p // 2) * sum(bool(t & T and t & U) for t in away)
            if value > 0 or R in special:
                score[R] = value
            elif beta:
                # Additional actual indicators of nonpositive gain may be kept.
                score[R] = 0
        assert special <= score.keys()
        # Off c, each charged intrinsic triple uses at least one pair
        # joining the two differences. A positive gain permits at most
        # one distinct such triple over all pairs in a row.
        cross = [(1 << a) | (1 << b) for a, b in product(bits(T ^ c), bits(U ^ c))]
        tables = [(P, self.pairs(P)) for P in cross]
        for R in set().union(*(S for _, S in tables)):
            if R & c:
                continue
            defect = 0
            for P, S in tables:
                if R & P == P:
                    t = S.get(R, -1)
                    if t < 0 or (defect and t and t != defect):
                        break
                    if t:
                        defect = t
            else:
                score[R] = p // 2 if defect else p
        for H in self.genuine:
            score[H] = p
        fixed = sum(debit.values()) + self.surcharge(c, p, branch) + 2 * p * (B.n - 5)
        return score, debit, fixed

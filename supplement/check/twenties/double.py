"""Dual calculations with two prescribed repetitions of AP triples.

Identifiers specify the terms of the inequality directly. For N=2**n
the positive row masks and negative AP hulls use absolute values below N.
Phases are N+j. For the two supports indexed by i=0,1 the mark for
site u is (2+i)N+u, the slack is (4+i)N, and a pair of labels P has
indicator -((2+i)N+P).
"""

from collections import Counter, defaultdict
from itertools import combinations
from math import lcm

from archive import blocks, integers
from board import bits, first, pitch, span
from contacts import Contacts


def canonical(B, T, U):
    return min(tuple(sorted((T, U))), tuple(sorted((B.reflect(T), B.reflect(U)))))


class Pair:
    """One pair of repeated triples, a pivot range and an omission condition.

    Branch 0 covers all cases. Branch 1 assumes that an omitting
    quartet exists at the common site, branch 2 that none exists.
    The entries of bal are the negatives of the residual coefficients.
    """

    def __init__(self, contacts, T, U, p, branch, lo, hi, den, late):
        B = self.B = contacts.B
        self.width = contacts.width
        self.T, self.U, self.c, self.branch, self.late = T, U, T & U, branch, late
        self.needs = set()
        N = B.N
        score, debit, self.fixed = contacts.objective(T, U, p, branch)
        rows = self.rows = {R for R in score if span(R, lo, hi)}
        self.period = lcm(*(pitch(R) for R in rows if R in B.legal))
        assert 1 <= self.period < N
        bal = self.bal = {R: -den * score[R] for R in rows}
        bal.update({-H: den * w for H, w in debit.items()})
        bal.update(dict.fromkeys(range(N, N + self.period), 0))
        self.marks = {}
        self.choices = {}
        self.slacks = {}
        self.owners = {}
        self.ids = {}
        for i, A in enumerate((T, U)):
            owners = self.owners[A] = {R for R in rows if R.bit_count() == 4 and R & A == A}
            assert len(owners) >= 2
            for v in bits((N - 1) ^ A):
                j = (2 + i) * N + v
                self.marks[j] = A, 1 << v
                bal[j] = 0
            j = (4 + i) * N
            self.slacks[j] = A
            bal[j] = p * den
            ids = self.ids[A] = {}
            for x, y in combinations(sorted(owners), 2):
                P = x ^ y
                j = -((2 + i) * N + P)
                K, _, _ = self.width.profile(P, A)
                self.choices[j] = A, P
                ids[j] = P
                bal[j] = -K * p * den

    def precluded(self, V):
        # Record the OR of all possible previous calculations that rule
        # out V. It will be required to contain an already proved case.
        options = {
            canonical(self.B, V, A) for A in (self.T, self.U) if (V & A).bit_count() == 1
        }
        assert self.late and options
        self.needs.add(frozenset(options))

    def clique(self, plus):
        assert len(set(plus)) == len(plus)
        if not plus:
            return
        N = self.B.N
        if max(plus) >= N:
            assert min(plus) >= N and max(plus) < N + self.period
            return
        if min(plus) <= -2 * N:
            A, _ = self.choices[min(plus)]
            rows = [R for R in plus if R > 0]
            assert len(rows) <= 1
            for j in plus:
                if j > 0:
                    continue
                V, P = self.choices[j]
                assert A == V
                if rows:
                    (R,) = rows
                    assert any(
                        R != A | 1 << v and R & (A | 1 << v) not in self.B.legal
                        for v in bits(P)
                    )
            return
        H = [-v for v in plus if v < 0]
        rows = [v for v in plus if v > 0]
        assert len(H) <= 1
        if H:
            assert all(R & H[0] and R & H[0] not in self.B.legal for R in rows)
        if self.late:
            for R, S in combinations(rows, 2):
                if R & S in self.B.legal:
                    assert R.bit_count() == S.bit_count() == 4 and (R & S).bit_count() == 3
                    self.precluded(R & S)
        else:
            self.B.incompatible(rows)

    def slack_rule(self, plus, b, slack):
        A = self.slacks[slack]
        if all(j in self.marks for j in plus):
            assert b >= 2 and len(plus) == len(set(plus))
            assert all(self.marks[j][0] == A for j in plus)
            return
        if b >= 3 and len(set(plus)) == len(plus) and set(plus) <= self.owners[A]:
            return
        cnt = Counter(plus)
        rows = [R for R in cnt if R > 0]
        assert len(rows) <= 1 and b >= 0
        R = rows[0] if rows else 0
        assert not rows or R in self.rows
        slope = cnt.pop(R, 0)
        assert cnt.keys() <= self.ids[A].keys()
        for j, P in self.ids[A].items():
            need = cnt[j] - b
            if need > 0:
                assert need <= self.width.occupied(P, A)
            if R and need + slope > 0:
                assert need + slope <= self.width.conditional(P, A, R)

    def validate(self, plus, b, minus):
        B, N = self.B, self.B.N
        if b == 1 and not minus:
            return self.clique(plus)
        if len(minus) == 1 and minus[0] in self.slacks:
            return self.slack_rule(plus, b, minus[0])
        if b < 0:
            assert not plus
            u = set(minus)
            assert len(u) == len(minus)
            if b == -2:
                assert u in self.owners.values()
            else:
                assert b == -1 and any(u == self.ids[A].keys() for A in self.ids)
            return
        assert b == 0
        if not minus:
            # In an interval of pivots the eligible label pairs for a row
            # missing A can be empty. Then its zero upper bound has no
            # indicator term on the right.
            for R in plus:
                assert R in self.rows
                if self.branch == 2 and R.bit_count() == 4 and not R & self.c:
                    continue
                assert any(
                    not R & A and all(P & ~R for P in choices.values())
                    for A, choices in self.ids.items()
                )
        elif -N < minus[0] < 0:
            (H,) = minus
            (R,) = plus
            assert abs(R) < N and (-H) & ~abs(R) == 0
        elif minus[0] >= 2 * N:
            (m,) = minus
            A, x = self.marks[m]
            (R,) = plus
            assert R in self.rows and R in B.legal and not R & A and R & x
        elif minus[0] >= N:
            (R,) = plus
            assert R in self.rows and R in B.legal
            d = pitch(R)
            assert self.period % d == 0
            assert sorted(minus) == list(range(N + first(R) % d, N + self.period, d))
        elif minus[0] <= -2 * N:
            (R,) = plus
            A, _ = self.choices[minus[0]]
            assert R in self.rows and not R & A
            allow = set(minus)
            assert all(j in allow for j, P in self.ids[A].items() if R & P == P)
        else:
            (R,) = minus
            assert R in self.rows and len(set(plus)) == len(plus)
            for j in plus:
                A, P = self.choices[j]
                assert R in self.owners[A] and (R ^ A) & P

    def price(self, rec, den, p):
        self.B.expand(rec)
        total = self.fixed * den
        for w, b, plus, r in rec["rules"]:
            assert type(w) is type(b) is int and w > 0
            assert all(type(i) is int and i in self.bal for i in plus + r)
            self.validate(plus, b, r)
            total += w * b
            for i in plus:
                self.bal[i] += w
            for i in r:
                self.bal[i] -= w
        total -= sum(
            v * (self.B.n - 3 if j in self.slacks else 1) for j, v in self.bal.items() if v < 0
        )
        return total // (p * den)


def check(B, marked):
    n = B.n
    assert 20 <= n <= 23
    target = B.B - 4
    triples = sorted(t for t, H in B.hull.items() if t == H)
    cases = {
        (T, U)
        for T, U in combinations(triples, 2)
        if (T & U).bit_count() == 1 and canonical(B, T, U) == (T, U)
    }
    archive = Contacts(B, marked)
    counts = Counter()
    covered = defaultdict(set)
    requires = defaultdict(set)
    high = 0
    for rec in blocks("double", n):
        T, U, p, den = integers(rec, "T", "U", "p", "den")
        case = T, U
        assert case in cases and den > 0
        lo, hi = rec.get("lo", 0), rec.get("hi", n - 1)
        late, branch = rec.get("late", 0), rec.get("branch", 0)
        assert all(type(x) is int for x in (lo, hi, late, branch))
        assert 0 <= lo <= hi < n and late in (0, 1) and branch in (0, 1, 2)
        obj = Pair(archive, T, U, p, branch, lo, hi, den, late)
        estimate = obj.price(rec, den, p)
        assert estimate <= target, (n, T, U, p, lo, hi, estimate, target)
        high = max(high, estimate)
        counts[p] += 1
        requires[case].update(obj.needs)
        for v in range(lo, hi + 1):
            for which in (1, 2):
                if branch in (0, which):
                    covered[case].add((v, which))

    for case in cases:
        for v in B.X:
            if all(
                sum(bool(span(A | 1 << i, v, v)) for i in bits((B.N - 1) ^ A)) >= 2
                for A in case
            ):
                assert all((v, b) in covered[case] for b in (1, 2)), (n, case, v)
    # No cyclic use of forbidden repetitions in late charts.
    done = set()
    while done != cases:
        new = {k for k in cases - done if all(done & w for w in requires[k])}
        assert new, cases - done
        done.update(new)
    print(
        "two repetitions",
        n,
        len(cases),
        "price counts",
        dict(counts),
        "maximum",
        high,
        flush=True,
    )

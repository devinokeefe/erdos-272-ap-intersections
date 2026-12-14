"""Portable integer replay for centered triples and small minimum-four boards."""

from pathlib import Path
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from math import comb, gcd
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
import dual

if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def key(a, b, c=()):
    return (tuple(sorted(a)), b, tuple(sorted(c)))


def flip(n, q):
    return int(f"{q:0{n}b}"[::-1], 2)


def rank(n, q):
    return (max(bits(q)) - min(bits(q)), min(q, flip(n, q)))


def mask(t):
    return sum(1 << i for i in t)


def bits(x):
    while x:
        y = x & -x
        yield y.bit_length() - 1
        x -= y


class Board:
    def __init__(self, n):
        self.n = n
        self.U = 1 << n
        self.total = 1 + comb(n, 2) + (n - 1) // 4
        self.triples = {
            mask((a, b, c)): mask(range(a, c + 1, gcd(b - a, c - b)))
            for a, b, c in combinations(range(n), 3)
        }
        self.legal = {
            mask(t) for size in (1, 2) for t in combinations(range(n), size)
        } | set(self.triples.values())
        assert len(self.triples) == comb(n, 3)

    @cache
    def unions(self, pair):
        assert pair.bit_count() == 2
        rows = {pair}
        for H in self.legal:
            if pair & H == pair:
                rows.update([H | R for R in rows])
        return rows

    @cache
    def bad(self, R):
        return tuple(
            t for s in combinations(bits(R), 3) if self.triples[t := mask(s)] & ~R
        )

    @cache
    def roots(self, C, limit):
        """All rows of size at least four through C with at most limit bad triples there."""
        assert C.bit_count() == 1 and limit <= 3
        ext = (self.U - 1) ^ C
        rows = {C | mask(t) for t in combinations(bits(ext), 3)}
        for i in bits(ext):
            for H in self.unions(C | 1 << i):
                if H.bit_count() < 4:
                    continue
                rows.add(H)
                rows.update(H | 1 << j for j in bits((self.U - 1) ^ H))
        kept = set()
        for R in rows:
            q = 0
            for i, j in combinations(bits(R ^ C), 2):
                if self.triples[C | 1 << i | 1 << j] & ~R:
                    q += 1
                    if q > limit:
                        break
            else:
                kept.add(R)
        return kept

    @cache
    def root4(self, C):
        ext = (self.U - 1) ^ C
        rows = {C | mask(s) for z in (3, 4) for s in combinations(bits(ext), z)}
        for i in bits(ext):
            for H in self.unions(C | 1 << i):
                if H.bit_count() >= 5:
                    rows.add(H)
                    rows.update(H | 1 << j for j in bits((self.U - 1) ^ H))
        return {x for x in rows if sum(1 for t in self.bad(x) if C & t) <= 4}

    @cache
    def unrooted(self):
        keep = [0] * self.U
        for K in self.triples.values():
            keep[K] += 1
        for i in range(self.n):
            k = 1 << i
            for start in range(k, self.U, 2 * k):
                for j in range(start, start + k):
                    keep[j] += keep[j - k]
        return {
            r
            for r, k in enumerate(keep)
            if r.bit_count() >= 3 and comb(r.bit_count(), 3) - k < 15
        }

    @cache
    def support(self, H, V):
        assert H in self.legal and H.bit_count() >= 2 and not H & V
        U = H
        candidates = {H}
        for J in self.legal:
            if J & H == H and not J & V:
                candidates.update([r | J for r in candidates])
                U |= J
        groups = []
        for r in sorted(candidates - self.legal, key=lambda x: (x.bit_count(), x)):
            for g in groups:
                if all(r & s not in self.legal for s in g):
                    g.append(r)
                    break
            else:
                groups.append([r])
        mats = [
            (
                W,
                ((self.U - 1) ^ V) ^ W,
                sum(any(x & ~W == 0 for x in g) for g in groups),
            )
            for W in candidates
        ]
        return U, len(groups), mats

    @cache
    def limit(self, H, V, R=0):
        top = 0
        for W, F, k in self.support(H, V)[2]:
            d = 2 if W.bit_count() == 2 else 1
            if R and not W & R:
                k = min((F & R).bit_count(), F.bit_count() // d)
            else:
                if R & H == H:
                    F &= ~R
                k += F.bit_count() // d
            top = max(top, k)
        return top

    def verify(self, r):
        n, N = self.n, self.U
        assert r["n"] == n
        mode = r["mode"]
        assert mode in (
            "small",
            "book",
            "graph",
            "matching",
            "plain",
            "quota",
            "witness",
        )
        D, B, G, M = [mode == s for s in ("small", "book", "graph", "matching")]
        P, L, d = r["P"], r["period"], r["den"]
        assert all(type(x) is int and x > 0 for x in (P, L, d)) and L < N
        top = comb(n - 1, 2)
        lo = r.get("lo")
        hi = r.get("hi")
        options = {}
        extra = {}
        rules = set()
        banks = {}
        W = {}
        edge = defaultdict(set)
        terms = defaultdict(set)
        sub = 0

        def rule(p, b=1, t=()):
            rules.add(key(p, b, t))

        if mode == "quota":
            assert 13 <= n <= 19 and P == 8 and r["Q"] == 3 and lo == hi

            def wt(t):
                return 1

            rows = {x for x in self.unrooted() if x.bit_count() >= 4}
            tag = 0
            assert 0 <= lo <= hi <= (n - 1) // 2
        elif mode == "witness":
            h = r["h"]
            assert 13 <= n <= 19 and P == 15 and 0 <= h <= (n - 1) // 2
            C = 1 << h

            def wt(t):
                return 5 if t & C else 1

            rows = {
                x
                for x in self.unrooted()
                if x.bit_count() >= 6 or x & C and x.bit_count() >= 4
            }
            tag = h
        elif mode == "plain":
            assert 1 <= P <= 15

            def wt(t):
                return 1

            rows = {x for x in self.unrooted() if x.bit_count() >= 4}
            tag = 0
            assert 0 <= lo <= hi <= (n - 1) // 2
        elif M:
            q, w = r["q"], r["w"]
            assert q in self.triples and ((P, w) in ((4, 1), (12, 4), (5, 1)))
            if lo is None:
                lo, hi = min(bits(q)), max(bits(q))

            def wt(t):
                return w if t & q else 0

            rows = {
                t
                for t in self.triples
                if t == q or ((q & t).bit_count() == 1 and rank(n, t) >= rank(n, q))
            }
            for j in bits(q):
                rows |= (
                    self.root4(1 << j) if P == 5 else self.roots(1 << j, (P - 1) // w)
                )
            rows = {x for x in rows if x == q or x & q in self.legal}
            tag = q
            assert min(bits(q)) <= lo <= hi <= max(bits(q))
        elif D:
            h = r["c"]
            assert 0 <= h <= (n - 1) // 2 and P == 15
            C = 1 << h

            def wt(t):
                return 5 if t & C else 1

            rows = {x for x in self.unrooted() if x & C or x.bit_count() >= 6}
            for v in bits((N - 1) ^ C):
                for A in self.legal:
                    if A & (C | 1 << v):
                        continue
                    j = (v + 2) * N + A
                    banks[j] = (v, A)
                    terms[v].add(j)
                    for u in bits(A):
                        edge[v, u].add(j)
            extra.update(dict.fromkeys(banks, 0))
            tag = h
        else:
            h, a, w, y = r["h"], r["a"], r["w"], r.get("y", 4)
            assert (
                0 <= h < n
                and 0 <= a < n
                and h != a
                and P == 12
                and w in (3, 4)
                and y in (0, 4)
            )
            assert not B or y == 4
            C = 1 << h
            A = 1 << a
            pair = C | A
            if B:
                lo, hi = 0, n - 1

            def wt(t):
                return w if t & C else y if t & A else 0

            rows = self.roots(C, 11 // w).copy()
            rows.update(t for t in self.triples if t & C and (G or t & A))
            if y:
                rows.update(self.roots(A, 11 // y))
            rows.update(x for x in self.legal if x.bit_count() >= 4)
            options = {
                2 * N + H: H for H in self.legal if H.bit_count() >= 2 and not H & pair
            }
            Z = {j: self.limit(H, pair) for j, H in options.items()}
            assert max(Z.values()) <= n - 2
            extra.update({j: P * z for j, z in Z.items()})
            debit = 3 * N
            extra[debit] = -P * (n - 2)
            tag = (h, a)
        assert 0 <= lo <= hi < n

        def value(x):
            if mode == "quota" and x.bit_count() == 4:
                return r["Q"]
            return P

        gain = {
            x: value(x) - sum(wt(t) for t in self.bad(x))
            for x in rows
            if x >= 1 << lo and x & ((2 << hi) - 1)
        }
        gain = {x: g for x, g in gain.items() if g > 0}
        T = [x for x in gain if x.bit_count() == 3]
        if M:
            rule(T, 5)
            rule([], -1, [q])
            for v in bits((N - 1) ^ q):
                rule([t for t in T if t >> v & 1])
            if len(T) > 1:
                for j, h in enumerate(bits(q), 3 * N):
                    extra[j] = 0
                    subedge = [t for t in T if t != q and t >> h & 1]
                    rule(subedge, 0, [j] * 4)
                    for v in bits((N - 1) ^ q):
                        rule([t for t in subedge if t >> v & 1], 0, [j])
                rule(extra)
        if D or G:
            rule(T, top)
        if G or B:
            leaves = [t for t in T if t & A]
            rest = [t for t in T if not t & A]
            rule([], -2, leaves)
            rule(options)
            rule([], -1, options)
            if G:
                rule(leaves, n - 3)
                rule([], -1, rest)
                rule(T + T, 0, leaves * (n - 1))
                rule(
                    T,
                    0,
                    [
                        j
                        for j, H in options.items()
                        for _ in range((n - 1) * H.bit_count() // 2)
                    ],
                )
                rule(T, 0, 5 * leaves)
                rule(T, 4, 4 * leaves)
                W = {i: j for j, i in enumerate(bits((N - 1) ^ C), 3 * N + 1)}
                extra.update(dict.fromkeys(W.values(), 0))
                rule(W.values(), 5)
                rule([j for j, H in options.items() if H.bit_count() >= 6], 0, [W[a]])
                for v in bits((N - 1) ^ pair):
                    rule([j for j, H in options.items() if H >> v & 1], 0, [W[v], W[a]])
                    rule([t for t in T if t >> v & 1], 0, leaves)
                    if abs(h - v) < abs(h - a):
                        rule([t for t in T if t >> v & 1], -1, leaves)
                for j, H in options.items():
                    if H.bit_count() == 2:
                        rule(T + [j] * (top - n + 1), top)
                if not y:
                    sub = 3 * N + n
                    cap = r["U"]

                    def capY(t, q=0):
                        i, j = bits(t ^ C)
                        return min(
                            self.limit(A | 1 << u, C, q)
                            + self.limit(A | 1 << v, C | 1 << u, q)
                            for u, v in ((i, j), (j, i))
                        )

                    assert rest and max(map(capY, rest)) <= cap
                    extra[sub] = P * cap
        costs = Counter()
        for t, K in self.triples.items():
            if K != t:
                costs[K] += wt(t)
        phases = range(N, N + L)
        total = sum(costs.values())
        coeff = {
            **gain,
            **extra,
            **{-K: -c for K, c in costs.items()},
            **dict.fromkeys(phases, 0),
        }
        slack = coeff
        for mass, b, pos, neg in r["rules"]:
            assert type(mass) is type(b) is int and mass > 0
            assert all(type(i) is int and i in slack for i in pos + neg)
            if key(pos, b, neg) in rules:
                pass
            elif sub and sub in pos:
                ct = Counter(pos)
                assert not neg and ct.pop(sub) == cap and set(ct) <= set(gain)
                if len(ct) == 1:
                    (j,) = ct
                    assert j in rest and b == cap and ct[j] <= cap - capY(j)
                else:
                    j, k = ct
                    assert ct[j] == ct[k] == b - cap
                    assert any(
                        i in rest and f & C and ct[i] <= cap - capY(i, f)
                        for i, f in ((j, k), (k, j))
                    )
            elif (G or B) and debit in neg:
                assert neg == [debit] * (n - 2) and b > 0
                ct = Counter(pos)
                (x,) = [i for i in ct if i in gain]
                assert ct.pop(x) == b and (x & pair or x in self.legal)
                z = (x & ~pair).bit_count()
                for j, count in ct.items():
                    H = options[j]
                    U, k, _ = self.support(H, pair)
                    if H & x == H:
                        upper = n - 2 - z + k
                    else:
                        assert not U & x
                        upper = z
                    assert 0 < count <= min(b, Z[j] - upper)
            else:
                assert len(pos + neg) == len(set(pos + neg)) and pos
                if b == 1:
                    assert not neg
                    if any(j in banks for j in pos):
                        chosen = [banks[j] for j in pos if j in banks]
                        v = chosen[0][0]
                        assert all(i == v for i, A in chosen)
                        left = [i for i in pos if i not in banks]
                        if left:
                            (x,) = left
                            assert x in gain
                            if x & (C | 1 << v):
                                assert all(
                                    x & A and x & A not in self.legal for _, A in chosen
                                )
                            else:
                                assert all(A & ~x for _, A in chosen)
                    elif any(j in options for j in pos):
                        (x,) = [i for i in pos if i not in options]
                        assert x in gain and all(
                            x & options[j] and x & options[j] not in self.legal
                            for j in pos
                            if j != x
                        )
                    elif pos[0] in phases:
                        assert all(i in phases for i in pos)
                    else:
                        assert all(i < N for i in pos)
                        xs = [i for i in pos if i > 0]
                        hs = [-i for i in pos if i < 0]
                        assert len(hs) <= 1
                        assert all(
                            x & z not in self.legal for x, z in combinations(xs, 2)
                        )
                        assert all(
                            x & K and x & K not in self.legal for x in xs for K in hs
                        )
                elif b == 0:
                    if D and not neg:
                        assert h < lo and all(
                            banks[i][0] < lo and banks[i][1] & ((1 << lo) - 1)
                            for i in pos
                        )
                    elif neg and neg[0] < 0:
                        (j,) = neg
                        if pos[0] in options:
                            assert all(options[i] & (-j) == -j for i in pos)
                        elif pos[0] in banks:
                            assert all(
                                banks[i][0] == banks[pos[0]][0]
                                and banks[i][1] & (-j) == -j
                                for i in pos
                            )
                        else:
                            assert (
                                len(pos) == 1
                                and pos[0] < N
                                and abs(pos[0]) & (-j) == -j
                            )
                    elif pos[0] in banks:
                        v = banks[pos[0]][0]
                        u = banks[neg[0]][0]
                        assert set(pos) <= edge[v, u] and set(neg) == edge[u, v]
                    else:
                        (x,) = pos
                        assert x in gain
                        if neg and neg[0] in banks:
                            v, u = bits(x ^ C)
                            assert x in T and set(neg) in (edge[v, u], edge[u, v])
                        elif neg and neg[0] in phases:
                            i, j, *_ = bits(x)
                            assert (
                                x in self.legal
                                and L % (j - i) == 0
                                and sorted(neg) == list(phases[i % (j - i) :: j - i])
                            )
                        elif neg and neg[0] in W.values():
                            assert set(neg) == {W[v] for v in bits(x & ~C)}
                        elif B or G:
                            assert x in leaves or not x & pair
                            assert set(neg) == {
                                j
                                for j, H in options.items()
                                if (H & x if x in leaves else H & x == H)
                            }
                        else:
                            raise ValueError((mode, b, pos, neg))
                else:
                    raise ValueError((mode, b, pos, neg))
        correction = {"quota": 5 * 41, "witness": 15 * (28 if n == 19 else n + 6)}.get(
            mode, 0
        )
        total = dual.upper(r, coeff, total, (self.total + (not D)) * P - correction)
        return tag, lo, hi, total // (d if correction else P * d)


def check(n, k):
    board = Board(n)
    need = set()
    if k == "B":
        need = {
            ((a, b), p)
            for a, b in combinations(range(n), 2)
            if a + b < n
            for p in range(n)
        }
    if k in ("L", "Q"):
        need = {(0, p) for p in range((n + 1) // 2)}
    if k in ("D", "W"):
        need = {(h, p) for h in range((n + 1) // 2) for p in range(n)}
    if k == "G":
        need = {
            ((a, b), p)
            for a in range(n)
            for b in range(n)
            if a != b and (a, b) < (n - 1 - a, n - 1 - b)
            for p in range(n)
        }
    if k == "M":
        need = {
            (q, p)
            for q in board.triples
            if q <= flip(n, q)
            for p in range(min(bits(q)), max(bits(q)) + 1)
        }
    seen = set()
    mx = 0
    cnt = 0
    for r in dual.charts(HERE / f"{k}{n}.xz"):
        assert (
            r["n"] == n
            and r["mode"]
            == dict(
                B="book",
                M="matching",
                D="small",
                G="graph",
                L="plain",
                Q="quota",
                W="witness",
            )[k]
        )
        tag, lo, hi, m = board.verify(r)
        cnt += 1
        mx = max(mx, m)
        seen.update((tag, v) for v in range(lo, hi + 1))
    print(
        k,
        n,
        cnt,
        "charts",
        mx,
        "peak",
        len(seen),
        "of",
        len(need),
        "unresolved",
        len(need - seen),
        flush=True,
    )
    assert seen == need
    for meth in (
        board.support,
        board.limit,
        board.bad,
        board.roots,
        board.root4,
        board.unions,
        board.unrooted,
    ):
        meth.cache_clear()


if __name__ == "__main__":
    for k in sys.argv[1]:
        for n in map(int, sys.argv[2:]):
            check(n, k)

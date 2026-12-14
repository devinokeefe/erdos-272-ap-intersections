"""Simultaneous repeated triple supports on 15 to 19 sites.

Static inequalities are numbered in lexicographic order of
(positive variables, right side, negative variables), lists sorted.
"""

from collections import Counter
from functools import lru_cache
from itertools import combinations, product
from math import gcd, lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from dual import charts

if not __debug__:
    raise RuntimeError("Enable assertions")

n = int(sys.argv[1])
assert 15 <= n <= 19
target = 2 + n * (n - 1) // 2 + (n - 1) // 4
allbits = (1 << n) - 1


def bits(m):
    while m:
        b = m & -m
        yield b.bit_length() - 1
        m ^= b


def mask(s):
    return sum(1 << i for i in s)


def reflect(T):
    return mask(n - 1 - i for i in bits(T))


def pitch(H):
    i = bits(H)
    return -next(i) + next(i)


triples = {
    mask((a, b, c)): mask(range(a, c + 1, gcd(b - a, c - b)))
    for a, b, c in combinations(range(n), 3)
}
ap3 = sorted(t for t, H in triples.items() if t == H)
legal = set(triples.values()) | {
    mask(L) for k in (1, 2) for L in combinations(range(n), k)
}
long = {H for H in legal if H.bit_count() >= 4}


def pairs():
    return [
        (T, U)
        for T, U in combinations(ap3, 2)
        if (T & U).bit_count() == 1
        and (T, U) <= tuple(sorted((reflect(T), reflect(U))))
    ]


@lru_cache(60000)
def info(R):
    bad = []
    held = set()
    for f in combinations(bits(R), 3):
        t = mask(f)
        H = triples[t]
        if H & ~R:
            bad.append(t)
        elif H != t:
            held.add(H)
    return bad, held


@lru_cache(None)
def unions(P, avoid=0):
    assert P.bit_count() == 2 and not P & avoid
    A = {P}
    for H in legal:
        if H & P == P and not H & avoid:
            A |= {J | H for J in A}
    return A


@lru_cache(None)
def pack(P, V):
    # Greedy clique partition of non-AP unions through P outside V.
    W = unions(P, V)
    C = []
    for R in sorted(W - legal, key=lambda r: (r.bit_count(), r)):
        for L in C:
            if all(R & S not in legal for S in L):
                L.append(R)
                break
        else:
            C.append([R])
    used = 0
    for R in W:
        used |= R
    return len(C), used


@lru_cache(None)
def pairpool(P):
    # All sets of size >=4 with at most one intrinsic triple on P.
    rows = {R | 1 << x for R in unions(P) for x in range(n)}
    return {R for R in rows if R.bit_count() >= 4}


@lru_cache(None)
def cpool(c, cut):
    # If the graph of intrinsic pairs through c has at most 3 edges and
    # >=4 vertices it has a vertex of degree <=1. Include all quartets.
    pool = {R for i in bits(c ^ allbits) for R in pairpool(c | 1 << i)}
    pool.update(mask(Q) | c for Q in combinations(bits(c ^ allbits), 3))
    candidates = set()
    cap = 4 if cut else 2
    for R in pool:
        bad = 0
        for a, b in combinations(bits(R ^ c), 2):
            if triples[(1 << a) | (1 << b) | c] & ~R:
                bad += 1
                if bad >= cap:
                    break
        else:
            candidates.add(R)
    return candidates


def edgecost(R, c):
    # Minimum cost of any nontrivial cut when b<=3.
    edges = [t ^ c for t in info(R)[0] if t & c]
    assert len(edges) <= 3
    V = R ^ c
    if V.bit_count() > 4:
        return 0
    return min(
        sum((e & A).bit_count() == 1 for e in edges)
        for k in range(1, V.bit_count())
        for L in combinations(bits(V), k)
        for A in (mask(L),)
    )


@lru_cache(None)
def resources(P, V):
    # Index candidate unions and the extra labels of each possible one-private-site row.
    work = unions(P, V)
    bare = sorted(work - legal, key=lambda R: (R.bit_count(), R))
    with_label = []
    for z in bits(allbits ^ (P | V)):
        H = triples[P | 1 << z]
        group = []
        for W in work:
            if W.bit_count() < 3 or W & 1 << z:
                continue
            R = W | 1 << z
            if H & ~R:
                group.append(R)
        with_label.append(group)
    return bare, with_label


@lru_cache(None)
def relief(P, V, H):
    bare, extra = resources(P, V)
    k, _ = pack(P, V)
    cliques = []
    for W in bare:
        if W & H not in legal:
            continue
        for Q in cliques:
            if all(W & U not in legal for U in Q):
                Q.append(W)
                break
        else:
            cliques.append([W])
    singles = sum(any(R & H in legal for R in group) for group in extra)
    unavailable = (H & ~V).bit_count() - 2 if P & H == P else 0
    paid = min(k, len(cliques)) + (n - 5 - unavailable + singles) // 2
    return min(n - 3, n - 5 + k - paid)


critical = {
    15: {(1057, 16513)},
    16: {(1057, 16513), (2114, 33026)},
    17: {(1057, 16513), (1057, 65793), (2114, 33026), (4161, 65793)},
    18: {(1057, 65793), (2114, 33026), (2114, 131586)},
    19: {(1057, 262657)},
}[n]


def canon(T, U):
    return min(tuple(sorted((T, U))), tuple(sorted((reflect(T), reflect(U)))))


@lru_cache(None)
def witness_ceiling(c):
    crossing = [t ^ c for t in triples if t & c and t not in legal]
    overcharges = []
    for A in legal:
        if A & c or A.bit_count() not in (3, 4):
            continue
        R = A | c
        b = sum(bool(t & c) for t in info(R)[0])
        if b <= 3:
            overcharges.append((A, edgecost(R, c)))
    costs = []
    for size in (4, 5):
        for S in combinations(bits(allbits ^ c), size):
            W = mask(S)
            costs.append(
                sum((W & e).bit_count() == 1 for e in crossing)
                + sum(k for A, k in overcharges if W & A == A)
            )
    return sorted(costs, reverse=True)[28 if n == 19 else n + 6]


class Model:
    def __init__(self, T, U, mode="base"):
        assert T in ap3 and U in ap3 and (T & U).bit_count() == 1
        restricted = mode.endswith("!")
        if restricted:
            mode = mode[:-1]
            assert (T, U) in critical
        relief_mode = mode.endswith("*")
        if relief_mode:
            mode = mode[:-1]
        augmented = mode.endswith("+")
        if augmented:
            mode = mode[:-1]
        assert mode in ("base", "third", "wide")
        self.T = T
        self.U = U
        c = T & U
        self.P = {"base": 2, "third": 6, "wide": 8}[mode]
        anchor = {"base": 1, "third": 2, "wide": 2}[mode]
        self.unit = self.P // 2
        self.rules = []
        self.seen = set()
        self.costs = Counter()
        for t, H in triples.items():
            if t != H and t & T and t & U:
                self.costs[H] += anchor if t & c else self.unit
        self.goal = self.P * (target - 2 * (n - 5)) - sum(self.costs.values())
        if mode == "wide":
            self.goal -= witness_ceiling(c) if restricted else 5 * (n - 6) + 10
        self.hulls = list(self.costs)
        pool = cpool(c, mode != "base").copy()
        for i, j in product(bits(T ^ c), bits(U ^ c)):
            pool.update(R for R in pairpool(1 << i | 1 << j) if not R & c)
        pool.update(long)
        special = {V | 1 << j for V in (T, U) for j in bits(allbits ^ V)}
        pool.update(special)
        self.rows = []
        self.obj = []
        for R in sorted(pool):
            if not R & c and R not in special and R not in long:
                # Stop after two intrinsic crossing triples.
                bad = 0
                for a, b in product(bits(R & T), bits(R & U)):
                    Q = (1 << a) | (1 << b)
                    if sum(bool(triples[Q | 1 << z] & ~R) for z in bits(R ^ Q)) >= 2:
                        bad = 2
                        break
                if bad >= 2:
                    continue
            gain = self.P - sum(
                (anchor if t & c else self.unit) for t in info(R)[0] if t & T and t & U
            )
            if mode == "wide" and R & c:
                gain -= edgecost(R, c)
            if R not in legal and (not R & T or not R & U):
                gain = 0
            if gain > 0 or R in special:
                self.rows.append(R)
                self.obj.append(gain)
        self.m = len(self.rows)
        self.y = {H: j + self.m for j, H in enumerate(self.hulls)}
        self.obj.extend(-self.costs[H] for H in self.hulls)
        self.upper = [1] * len(self.obj)
        owners = {}
        for i, R in enumerate(self.rows):
            bad, held = info(R)
            for t in bad:
                owners.setdefault(t, []).append(i)
            for H in held:
                if H in self.y and (H == R or R not in self.y):
                    self.add([i], 0, [self.y[H]])
        for H in self.hulls:
            possible = sorted(
                (info(H)[1] - {H}) & self.y.keys(), key=int.bit_count, reverse=True
            )
            parents = []
            for J in possible:
                if not any(J & K == J for K in parents):
                    self.add([self.y[H]], 0, [self.y[J]])
                    parents.append(J)
        for t, L in owners.items():
            H = triples[t]
            labels = L + ([self.y[H]] if H in self.y else [])
            if len(labels) > 1:
                self.add(labels)
        # Genuine APs have a consistent residue modulo the lcm.
        aps = [
            (i, R, pitch(R))
            for i, R in enumerate(self.rows)
            if R in legal and pitch(R) > 1
        ]
        period = lcm(*(d for i, R, d in aps))
        phases = self.vars(period)
        self.add(phases)
        for i, R, d in aps:
            self.add([i], 0, phases[next(bits(R)) % d :: d])
        # Activation of sites in AP members missing either book.
        q = {}
        slack = {}
        chosen = {}
        for V in (T, U):
            q[V] = [
                i for i, R in enumerate(self.rows) if R.bit_count() == 4 and V & R == V
            ]
            self.add([], -2, q[V])
            missing = [i for i, R in enumerate(self.rows) if not R & V and R in legal]
            assert all(self.rows[i] in legal for i in missing)
            sites = self.vars(n - 3)
            slack[V] = self.vars(1, -self.P, n - 3)[0]
            self.add(sites, 2, [slack[V]])
            self.add(q[V], 3, [slack[V]])
            for k, a in zip(sites, bits(allbits ^ V)):
                for i in missing:
                    if self.rows[i] & 1 << a:
                        self.add([i], 0, [k])
        for V in (T, U):
            ids = []
            for i, j in combinations(q[V], 2):
                P = self.rows[i] ^ self.rows[j]
                b, _ = pack(P, V)
                k = self.vars(1, self.P * b)[0]
                ids.append((i, j, P, k))
            chosen[V] = ids
            self.add([k for i, j, P, k in ids])
            self.add([], -1, [k for i, j, P, k in ids])
            for h in q[V]:
                self.add([k for i, j, P, k in ids if h in (i, j)], 0, [h])
            for i, R in enumerate(self.rows):
                if not R & V:
                    self.add([i], 0, [k for _, _, P, k in ids if R & P == P])
                elif (R & V).bit_count() >= 2:
                    bad = {
                        j
                        for j in q[V]
                        if self.rows[j] != R and R & self.rows[j] not in legal
                    }
                    if len(bad) > 1:
                        self.add(
                            [i] + [k for j, l, P, k in ids if j in bad or l in bad]
                        )
        for V in (T, U):
            ids = chosen[V]
            data = []
            for _, _, P, k in ids:
                _, C = pack(P, V)
                data.append((P, k, C, (n - 5) // 2 if P == C else 0))
            self.add([k for _, k, _, a in data for _ in range(a)], 0, [slack[V]])
            for i, R in enumerate(self.rows):
                if R not in legal and not augmented:
                    continue
                a = (R & ~V).bit_count()
                costs = [
                    (
                        k,
                        max(
                            drop,
                            (
                                a - 2
                                if R in legal and R & P == P
                                else n - 5 - a if not R & C else 0
                            ),
                        ),
                    )
                    for P, k, C, drop in data
                ]
                mx = max(v for k, v in costs)
                if mx > 0:
                    self.add(
                        [i] * mx + [k for k, v in costs for _ in range(v)],
                        mx,
                        [slack[V]],
                    )
            if relief_mode:
                for i, R in enumerate(self.rows):
                    if R in legal and R.bit_count() >= 6 and pitch(R) == 1:
                        debits = [(k, relief(P, V, R)) for P, k, _, _ in data]
                        mx = max(b for _, b in debits)
                        if mx > 0:
                            self.add(
                                [i] * mx + [k for k, b in debits for _ in range(b)],
                                mx,
                                [slack[V]],
                            )
        if restricted:
            self.exclusive = []
            for V in ap3:
                forbidden = any(
                    (V & Z).bit_count() == 1 and canon(V, Z) not in critical
                    for Z in (T, U)
                )
                if forbidden:
                    ids = [
                        i
                        for i, R in enumerate(self.rows)
                        if R.bit_count() == 4 and R & V == V
                    ]
                    if len(ids) > 1:
                        self.add(ids)
                    self.exclusive.append(V)
        self.rules.sort()
        self.static = len(self.rules)

    def vars(self, count, obj=0, upper=1):
        v = list(range(len(self.obj), len(self.obj) + count))
        self.obj.extend([obj] * count)
        self.upper.extend([upper] * count)
        return v

    def add(self, P, b=1, N=()):
        rule = (tuple(sorted(P)), b, tuple(sorted(N)))
        if rule not in self.seen:
            self.rules.append(rule)
            self.seen.add(rule)

    def clique(self, P):
        assert all(type(i) is int for i in P) and len(set(P)) == len(P)
        assert all(0 <= i < self.m + len(self.hulls) for i in P)
        for i, j in combinations(sorted(P), 2):
            assert i < self.m
            S = self.rows[j] if j < self.m else self.hulls[j - self.m]
            intersection = self.rows[i] & S
            assert intersection not in legal or (
                hasattr(self, "exclusive")
                and j < self.m
                and self.rows[i].bit_count() == self.rows[j].bit_count() == 4
                and intersection in self.exclusive
            )
            assert intersection or j < self.m

    def check(self, rec):
        assert rec["goal"] == self.goal
        den = rec["den"]
        assert type(den) is int and den > 0
        res = [v * den for v in self.obj]
        total = 0
        for j, a in rec["static"]:
            assert type(a) is int and a > 0 and type(j) is int and 0 <= j < self.static
            P, b, N = self.rules[j]
            total += a * b
            for i in P:
                res[i] -= a
            for i in N:
                res[i] += a
        for a, P in rec["extra"]:
            assert type(a) is int and a > 0
            self.clique(P)
            total += a
            for i in P:
                res[i] -= a
        total += sum(max(0, x) * u for x, u in zip(res, self.upper))
        assert total == rec["total"], (total, rec["total"])
        assert total < den * self.goal
        return (total - den * self.goal) // (self.P * den) + target


def run():
    expected = set(pairs())
    assert critical <= expected
    records = {}
    for rec in charts(HERE / f"DUO{n}.xz"):
        pair = rec["T"], rec["U"]
        assert pair in expected and pair not in records
        assert rec["interval"] is None
        assert not rec["mode"].endswith("!") or pair in critical
        records[pair] = rec
    assert set(records) == expected
    counts = Counter()
    peak = 0
    # No rule depending on unique quartet support is used in the first pass.
    # That pass supplies the premise for records marked with an exclamation.
    for batch in [expected - critical, critical]:
        for T, U in sorted(batch):
            rec = records[T, U]
            model = Model(T, U, rec["mode"])
            peak = max(peak, model.check(rec))
            counts[rec["mode"]] += 1
    assert peak < target
    print(
        n, "repeated supports", len(expected), dict(counts), "upper", peak, flush=True
    )


if __name__ == "__main__":
    run()

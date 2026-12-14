"""Geometric checks for quintuples sharing no four-term AP."""
from itertools import combinations, permutations

V = set(range(36))


def completions(a, b):
    C = {2 * a - b, 2 * b - a}
    if (a + b) % 2 == 0:
        C.add((a + b) // 2)
    return C & V


def ap(sites):
    s = sorted(sites)
    return len({v - u for u, v in zip(s, s[1:])}) <= 1


def contacts():
    """Bounds on completions crossing two rows omitting x."""
    signatures = set()
    crossings = 0
    for x in range(18):
        adj = {i: completions(x, i) for i in V - {x}}
        edges = [(i, j) for i in adj for j in adj[i] if i < j]
        for (a, b), (c, d) in combinations(edges, 2):
            if {a, b}.isdisjoint({c, d}):
                crossings += 1
                assert not (completions(a, c) & completions(b, d)
                            and completions(a, d) & completions(b, c))
        for X in combinations(adj, 4):
            # X is an omitting row less the distinguished common vertex.
            signature = {}
            for i, y in enumerate(X):
                for z in adj[y]:
                    if z not in X:
                        signature[z] = signature.get(z, 0) | (1 << i)
            signatures.add(tuple(sorted(signature.values())))
    for sig in signatures:
        for k, threshold, cap in [(4, 9, 3), (3, 7, 2), (2, 4, 3)]:
            partners = 0
            for U in map(sum, combinations((1, 2, 4, 8), k)):
                weights = sorted(((m & U).bit_count() for m in sig), reverse=True)
                assert sum(weights[:k]) <= 3 * k - 2
                assert sum(weights[:k - 1]) < threshold
                partners += sum(sum(row) >= threshold for row in combinations(weights, k))
            assert partners <= cap
    print('Quintuple crossings', crossings, 'signatures', len(signatures))


def at_most(rows, compatible, bound):
    """Verify an upper bound on a pairwise compatible subfamily."""
    edges = []
    for i,R in enumerate(rows):
        edges.append(sum(1 << j for j in range(i+1,len(rows))
                         if compatible(R,rows[j])))

    def test(pool, need):
        assert need > 0
        while pool.bit_count() >= need:
            first = pool & -pool
            pool -= first
            test(pool & edges[first.bit_length()-1], need-1)
    test((1 << len(rows))-1, bound+1)


def geometry():
    """All patterns of triples. Normalization here removes translation only."""
    normalized = set()
    heavy = []
    owners = {}
    for tail in combinations(range(1,36), 4):
        R = (0,) + tail
        pattern = tuple(T for T in combinations(range(5),3) if ap(R[i] for i in T))
        assert len(pattern) <= 4
        normalized.add(pattern)
        if len(pattern) < 3:
            continue
        for start in range(36 - R[-1]):
            row = {start+i for i in R}
            if len(pattern) == 4:
                heavy.append(row)
            for T in pattern:
                core = frozenset(start + R[i] for i in T)
                owners.setdefault(core, []).append(row - core)

    def compatible(A, B):
        common = A & B
        return 1 <= len(common) <= 3 and ap(common)

    at_most(heavy, compatible, 17)
    for extras in owners.values():
        at_most(extras, set.isdisjoint, 8)
    print('Four triples', len(heavy), 'rows. Three or more at', len(owners), 'cores')

    slots = {
        2: (((1, 3), (2, 3)),),
        3: (((0, 2), (1, 3), (2, 3)), ((1, 2), (0, 3), (2, 3))),
        4: (((0, 2), (1, 2), (0, 3), (1, 3)), ((0, 1), (0, 3), (1, 3), (2, 3))),
    }

    def assign(choices, available, used):
        if not choices:
            return True
        for pair in choices[0]:
            if pair in used:
                continue
            for i, (a, b) in enumerate(available):
                if pair[0] <= a and pair[1] <= b:
                    rest = available[:i] + available[i + 1:]
                    if assign(choices[1:], rest, used | {pair}):
                        return True
        return False

    ordered = set()
    for pattern in normalized:
        for perm in permutations(range(5)):
            ordered.add(tuple(sorted(tuple(sorted(perm[i] for i in T)) for T in pattern)))
    for pattern in ordered:
        for s in {max(2, len(pattern)), max(3, len(pattern))}:
            choices = [list(combinations(T, 2)) for T in pattern]
            choices.extend([list(combinations(range(5), 2))] * (s - len(choices)))
            assert any(assign(choices, row, set()) for row in slots[s])
    print('Quintuple triple patterns', len(normalized), 'ordered', len(ordered))


def check():
    contacts()
    geometry()

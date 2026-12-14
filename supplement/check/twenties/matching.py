"""A count for five disjoint pairs using only the ordering of their sites."""

from itertools import combinations, permutations, product


def patterns():
    # Sites are indexed 0 < 1 < 2 < 3 < 4. Each triple pattern is
    # a superset of potentially present AP triples in some such order.
    left = [(0, 1, j) for j in (2, 3, 4)]
    mid = [((0, 2, 4), (1, 2, 3)), ((0, 2, 3),), ((1, 2, 4),)]
    right = [(j, 3, 4) for j in (0, 1, 2)]
    for a, b, c in product(left, mid, right):
        triples = {a, *b, c}
        fours = {s for s in combinations(range(5), 4) if s[:3] in triples and s[1:] in triples}
        for p in permutations((1, 2, 4, 8, 16)):
            yield frozenset(sum(p[j] for j in s) for s in triples | fours)


def verify():
    profiles = sorted(set(patterns()), key=sorted)
    anything = (1 << len(profiles)) - 1
    # Common coordinates are exactly the complement of the difference.
    # At distance 3 or 4 there is no additional restriction.
    accept = [
        (
            anything
            if d.bit_count() in (3, 4)
            else sum(1 << i for i, p in enumerate(profiles) if (31 ^ d) in p)
        )
        for d in range(32)
    ]
    # Translation by a chosen word fixes 00000. Of each remaining
    # antipodal pair {i,31^i}, at most one word can appear.
    agenda = [(1, ((0, anything),))]
    reached = [0] * 12
    while agenda:
        i, selected = agenda.pop()
        k = len(selected)
        reached[k] += 1
        assert k < 11, selected
        if k + 16 - i < 11:
            continue
        agenda.append((i + 1, selected))
        for x in (i, 31 ^ i):
            fresh = anything
            updated = []
            for y, allowed in selected:
                possible = accept[x ^ y]
                fresh &= possible
                if not fresh or not allowed & possible:
                    break
                updated.append((y, allowed & possible))
            else:
                agenda.append((i + 1, (*updated, (x, fresh))))
    print("ordered templates", 27, "distinct relabelled patterns", len(profiles))
    print("partial states", reached, "total", sum(reached))
    assert reached[11] == 0

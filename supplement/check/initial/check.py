"""The rooted estimate, diagonal signs, and clique tests through order 12.

All numbers except the rational tail estimate are integers. No data files.
"""
from fractions import Fraction
from itertools import combinations
from math import comb, gcd

if not __debug__:
    raise RuntimeError("Assertions must be enabled")


def rooted():
    primes = [p for p in range(2, 121) if all(p % j for j in range(2, p))]
    assert sum((Fraction(1, p*p) for p in primes), Fraction(1, 120)) < Fraction(46, 100)

    def primitive(a, b):
        return sum(gcd(i, j) == 1 for i in range(1, a+1) for j in range(1, b+1))

    def triangle(v):
        return sum(gcd(i, j) == 1 for i in range(1, v+1) for j in range(1, i+1))

    negative = []
    for a in range(50):
        for b in range(50-a):
            e = triangle(a) + triangle(b) + primitive(a, b) - a - b - a*b
            if e < 0:
                negative.append((a, b, e))
    assert negative == [(2, 2, -1), (4, 4, -1), (6, 6, -1)]
    print("Rooted estimate, 1275 rectangles:", negative, flush=True)


def progressions(n):
    # A positive length, positive pitch and a fitting start.
    valid = [False] * (1 << n)
    for length in range(1, n+1):
        for pitch in range(1, n+1):
            for a in range(n - (length-1)*pitch):
                valid[sum(1 << (a+i*pitch) for i in range(length))] = True
    return valid


def signs():
    valid = progressions(12)
    minus = [a for a in range(4096) if valid[a] and a.bit_count() in (3, 4, 6, 8)]
    seven = [a for a in range(4096) if valid[a] and a.bit_count() == 7]
    hist = [[] for _ in range(9)]
    for row in range(1, 4096):
        size = row.bit_count()
        if size <= 8:
            d = 1 - size + comb(size, 2) - sum(row & a == a for a in minus)
            if valid[row]:
                assert d + sum(row & a == a for a in seven) == 0
            else:
                assert d >= 1
                hist[size].append(d)
    print("Crooked sets, minima by size:", [(len(h), min(h)) for h in hist[3:]], flush=True)


def exclude(valid, rows, target):
    # Vertices indexed in a fixed, dense-first order. The ordering heuristic
    # affects the number of calls only. Neighbour masks never contain self.
    rows.sort(key=lambda x: x, reverse=True)
    scores = {x: sum(valid[x & y] for y in rows) for x in rows}
    rows.sort(key=scores.get, reverse=True)
    adj = [sum(1 << i for i, y in enumerate(rows) if x != y and valid[x & y])
           for x in rows]
    calls = 0

    def visit(mask, need):
        nonlocal calls
        calls += 1
        assert need > 1 or mask == 0
        rest, count, later = mask, 0, []
        while rest:
            # One independent class. Candidates must be non-neighbours of
            # every vertex previously chosen in this class.
            count += 1
            choices = rest
            while choices:
                bit = choices & -choices
                i = bit.bit_length() - 1
                choices = (choices ^ bit) & ~adj[i]
                rest ^= bit
                if count >= need:
                    later.append(i)
        for i in reversed(later):
            mask ^= 1 << i
            next_mask = mask & adj[i]
            if next_mask.bit_count() >= need-1:
                visit(next_mask, need-1)

    visit((1 << len(rows)) - 1, target)
    return calls


def board(n):
    valid = progressions(n)
    q = (n-1)//4
    bound = 1 + comb(n, 2) + q
    sets = [x for x in range(1 << n) if x.bit_count() >= 2]
    big = [exclude(valid, [y for y in sets if y != x and valid[x & y]], bound)
           for x in sets if x.bit_count() >= 9]
    seven = [x for x in sets if valid[x] and x.bit_count() == 7]
    small = []
    for windows in combinations(seven, q+1):
        keep = [x for x in sets if x.bit_count() <= 8
                and all((x & a) == 0 or valid[x & a] for a in windows)]
        small.append(exclude(valid, keep, bound+1))
    assert len(big) == sum(comb(n, j) for j in range(9, n+1))
    assert len(small) == comb(max(0, n-6), q+1)
    print(n, len(big), sum(big), len(small), sum(small), flush=True)


if __name__ == "__main__":
    rooted()
    signs()
    print("n, large rows, calls, window lists, calls")
    for order in range(1, 13):
        board(order)
    print("PASS initial")

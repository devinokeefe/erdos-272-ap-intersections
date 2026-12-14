"""Finite partitions for short rows containing two prescribed sites."""
from itertools import combinations
from math import gcd, lcm


# Each part starts with a coordinate or None, followed by lexicographic
# indices (from zero) of the increasing tuples in the part.
PARTS = {
    (4, 6): (
        (-240, 0), (-180, 2), (-120, 4), (-90, 12), (-60, 28), (-40, 30), (-30, 14),
        (-20, 39), (-15, 42), (0, 65), (12, 43), (15, 31), (20, 52), (30, 33),
        (40, 56, 41, 55, 57), (45, 44), (60, 3), (75, 45), (80, 40), (90, 58), (100, 54),
        (120, 59, 26, 47), (150, 60), (180, 61), (240, 29), (300, 67), (None, 9),
        (None, 19, 5, 16, 18, 20, 21), (None, 34), (None, 66), (None, 10),
        (None, 62, 36, 63, 15, 35, 37, 51, 64), (None, 27),
        (None, 22, 6, 13, 23, 25, 1, 7, 8, 17, 24), (None, 53), (None, 48, 32, 38, 49, 50),
        (None, 46), (None, 11),
    ),
    (4, 5): (
        (-36, 0), (-24, 3), (-12, 2), (-6, 11), (-4, 14), (0, 6, 1, 4, 7), (3, 15), (4, 17),
        (6, 22, 8, 13, 21, 23), (8, 16), (12, 10), (16, 18), (18, 12), (24, 9), (36, 24),
        (48, 25), (None, 20), (None, 19), (None, 5),
    ),
    (5, 5): (
        (-24, 2), (-12, 1, 3, 5, 6), (-6, 8), (-4, 10), (0, 0), (4, 4), (6, 12), (8, 14),
        (9, 11), (12, 17), (16, 13), (18, 15), (24, 9, 16), (36, 7),
    ),
    (5, 6): (
        (-240, 0), (-180, 3), (-120, 10), (-90, 11), (-60, 25), (-40, 27), (-30, 30),
        (-20, 35), (-15, 38), (0, 51, 20, 37, 50, 52), (12, 39), (15, 42),
        (20, 44, 29, 34, 45, 46), (30, 28), (40, 18, 5, 15, 19), (45, 40), (60, 2), (75, 41),
        (80, 36), (90, 21, 13, 22), (100, 49), (120, 31), (150, 54), (180, 26), (240, 58),
        (300, 59), (None, 9), (None, 23, 32, 53, 56, 14, 47, 57), (None, 12, 1, 7, 16, 17),
        (None, 48), (None, 8, 24, 33, 43, 55), (None, 6, 4),
    ),
    (6, 6): (
        (-180, 2), (-120, 7), (-90, 8), (-60, 1, 5, 6, 9, 12, 13, 16), (-40, 19), (-30, 3),
        (-20, 25), (-15, 27), (0, 0), (15, 20), (20, 4, 11, 14), (30, 10, 22, 31),
        (40, 21, 24), (45, 30), (48, 28), (60, 41), (75, 29), (80, 32), (90, 33), (100, 35),
        (120, 15, 26, 34, 36, 37), (150, 38), (180, 17, 23, 39, 40), (240, 18),
    ),
}


def shapes(a, b):
    D = lcm(*range(1, b))
    coordinates = range(-(b - 2) * D, (b - 1) * D + 1)
    hull = {i: set(range(min(0, i), max(D, i)+1, gcd(D, i))) for i in coordinates
            if i not in (0, D) and max(D, i) - min(0, i) < b * gcd(D, i)}
    rows = []
    for k in range(a, b+1):
        for other in combinations(hull, k - 2):
            row = {0, D, *other}
            if all(hull[i] <= row for i in other):
                rows.append(tuple(sorted(row)))
    return sorted(rows)


def check():
    for a,b,e,count in ((4,5,3,26), (4,6,12,68), (5,5,0,18), (5,6,6,60), (6,6,0,42)):
        rows = shapes(a,b)
        assert len(rows) == count
        used = set()
        indices = []
        for site,*part in PARTS[a,b]:
            indices.extend(part)
            if site is None:
                e -= 1
            else:
                assert site not in used and all(site in rows[i] for i in part)
                used.add(site)
            for i,j in combinations(part, 2):
                common = sorted(set(rows[i]) & set(rows[j]))
                assert len({y-x for x,y in zip(common,common[1:])}) > 1
        assert e == 0 and sorted(indices) == list(range(count))
        print('Fixed pair', a, b, 'shapes', count, 'labelled parts', len(used))

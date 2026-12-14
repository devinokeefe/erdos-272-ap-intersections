"""Work the central chart in the paper and recover its objective from all subsets."""
from collections import Counter
from itertools import combinations
from math import comb, gcd
from pathlib import Path
from charts import Board, dual


def example():
    n, q = 13, 6
    stream = Path(__file__).with_name("L13.xz")
    rec, = (r for r in dual.charts(stream) if r["lo"] == q)
    assert rec["hi"] == q and rec["period"] == 12 and rec["mode"] == "plain"
    d, value = rec["den"], rec["P"]
    assert (d, value) == (32, 7)
    assert Board(n).verify(rec) == (0, q, q, 82)

    # Full enumeration independent of the subset transform in charts.py.
    triples = {}
    residual = Counter()
    for a, b, c in combinations(range(n), 3):
        if c-b != b-a:
            mask = (1 << a) + (1 << b) + (1 << c)
            hull = sum(1 << i for i in range(a, c+1, gcd(b-a, c-b)))
            triples[mask] = hull
            residual[-hull] -= d
    assert len(triples) == 250 and len(residual) == 77
    gains = Counter()
    for row in range(1 << n):
        sites = [i for i in range(n) if row >> i & 1]
        if len(sites) < 4 or not (min(sites) <= q <= max(sites)):
            continue
        gain = value - sum(1 for t, h in triples.items() if row & t == t and h & ~row)
        if gain > 0:
            gains[gain] += 1
            residual[row] = d*gain
    assert gains == {1: 122, 2: 50, 3: 407, 4: 248, 5: 22, 7: 65}

    assert len(rec["rules"]) == 419 and rec["rules"][0] == [143, 0, [85], [-85]]
    charge = 0
    for mass, bound, pos, neg in rec["rules"]:
        charge += mass * bound
        for x in pos:
            residual[x] -= mass
        for x in neg:
            residual[x] += mass
    assert charge == 10500 and Counter((+residual).values()) == {1: 76, 2: 1}
    upper = d*len(triples) + charge + sum((+residual).values())
    goal = d*value*(2 + comb(n, 2) + (n-1)//4)
    assert upper == 18578 < goal == 18592
    print("Worked chart at 13 sites", len(triples), sum(gains.values()), upper, goal)


if __name__ == "__main__":
    example()

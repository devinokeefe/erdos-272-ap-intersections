"""Check the finite estimates for orders 80 through 999.

The data give partitions, test parameters and integral multipliers.
All bounds, prices, implications and coverage checks are recomputed.
"""
from collections import Counter
import json
import lzma
from math import isqrt
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("This proof needs assertions")

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))

from large import bounds, centers, labels, near, profiles, triples, tight, pivot
from large.bounds import ceiling, evaluate
from common import launch
from common.dual import bad_number

statistics = Counter()


def upper_s(n):
    if n < 130:
        return 15
    if n < 141:
        return 16
    if n < 152:
        return 17
    if n < 380:
        return 29
    if n < 576:
        return 33
    return isqrt(4*n-1)


def prices(z, receipt, added=(), facts=None):
    terms = [(tuple(key), multiplier) for key, multiplier in receipt]
    statistics['combinations'] += 1
    return evaluate(z, terms, added, facts)


def leaf(z, node, goal, facts):
    kind, *data = node
    if kind == 's':
        assert not data
        assert 152 <= z.n <= 249 and goal >= ceiling(152) and z.l>=28
        return
    if kind == 'n':
        # Remove a single padding site for the smaller of two orders.
        a,b = data
        assert not facts and goal == ceiling(z.n-1)
        walk(z._replace(n=z.n-1).trimmed(), a, goal, {})
        return walk(z, b, ceiling(z.n), {})
    if kind == 'p':
        receipt, = data
        assert prices(z, receipt, facts=facts) <= goal, z
        return
    if kind == 'v':
        step, = data
        flag = 2 if z.m>=5 else 1 if z.a>=5 else 3 if z.l>=5 else 0
        ray = profiles.vertex(z.n,z.m,z.s,1)
        assert pivot.cap(z.n,z.p,flag,z.G,z.g,step,ray)+z.h <= goal, z
        statistics['pivots'] += 1
        return
    if kind == 'w':
        charge, receipt, method, level, step, child = data
        assert all(type(x) is int for x in (method,level,step,*charge))
        assert prices(z, receipt, tuple(charge), facts) <= goal, z
        new = facts.copy()
        z = tight.force(z, charge, new, method, level, step)
        statistics['implications',method] += 1
        return walk(z, child, goal, new)
    if kind == 'c':
        charge, p, level, receipt, child = data
        kind, k, q, w = charge
        assert all(type(x) is int for x in (p,level,*charge))
        assert 1 <= q <= 5 and 1 <= w <= q*z.n*z.n
        assert kind == 9 and z.m <= k <= z.a
        # A strict family must pay at least w on the retained rows.
        assert prices(z, receipt, tuple(charge),facts) <= goal, z
        # Count the nonunit rows shorter than k separately.
        n = z.n
        assert 0 <= p <= max(0,z.p-profiles.stock(n,z.m)+profiles.stock(n,k))
        lost = centers.losses(n,k,z.b,z.s,p,q,w,level)
        cap = profiles.genuine(n,k)+profiles.through(n,z.m,k)-sum(lost)
        statistics['centers',level] += 1
        assert cap < z.G
        return walk(z._replace(G=cap).trimmed(), child, goal, facts)
    raise AssertionError(kind)


def walk(z, node, goal, facts):
    if z is None:
        assert node == []
        return
    assert type(node) is list and node
    if type(node[0]) is int:
        i, v, left, right = node
        assert type(v) is int
        a,b = z.split(i,v)
        walk(a, left, goal, facts)
        walk(b, right, goal, facts)
    else:
        leaf(z, node, goal, facts)


def release():
    # Different orders use different endpoint and support tables.
    for module in (profiles,near,labels,labels.local(),triples,centers,tight):
        for name,obj in vars(module).items():
            if name.startswith('_') or name in ('local','worker','stock','loose','prime','sieve','chains'):
                continue
            if hasattr(obj, 'cache_clear'):
                obj.cache_clear()


def records(data, start, end):
    expected = start
    for lo,n,tree in data:
        assert type(lo) is type(n) is int and expected == lo <= n <= end
        s = upper_s(n)
        assert all(upper_s(k) <= s for k in range(lo,n+1))
        walk(bounds.initial(n,4,s,s), tree, ceiling(lo), {})
        statistics['ranges'] += 1
        release()
        expected = n+1
    assert expected == end+1


PARTS = (
    (80, 102, "lower"),
    (103, 151, "inner"),
    (152, 200, "nearby"),
    (201, 249, "middle"),
    (250, 349, "center"),
    (350, 479, "west"),
    (480, 999, "east"),
)


def check():
    next_order = 80
    for lo, hi, name in PARTS:
        assert lo == next_order
        source = (here / (name + ".xz")).read_bytes()
        data = json.loads(lzma.decompress(source), parse_float=bad_number,
                          parse_constant=bad_number)
        records(data, lo, hi)
        print("Certificate", name + ".xz", flush=True)
        print("Passed", lo, hi, dict(statistics), flush=True)
        next_order = hi + 1
    assert next_order == 1000
    launch.finish()
    print("Large finite range", dict(statistics))
    assert next_order == 1000
    assert (statistics["ranges"], statistics["combinations"], statistics["pivots"]) == (323, 357168, 175)
    print("PASS large")


if __name__ == '__main__':
    check()

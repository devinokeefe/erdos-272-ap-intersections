"""Actual minimum five and first empty intersection through seven."""
from dataclasses import replace
from functools import cache
from common import blocks
from six import bands, prices


def partial(c, p):
    # Partial quintuple intersections. Also include quintuple-sextuple
    # intersections up to three regardless of any further witness.
    return max(max(bands.lists(c,p,5,5,z,True),
                   bands.lists(c,p,5,6,z,z==4))
               for z in (2,3,4))


class Core:
    """A four-point overlap contained or missed by every short member."""
    def __call__(self, c, p):
        return bands.lists(c,p,5,6,4,False)

    def offers(self, c, L, J, w):
        n = c.n
        small = (n-4) + 2*(n-6)
        for u in (32,33):
            cost = bands.debit(n,7,21,15) + (u-21)*small + bands.debit(n,8,u,21)
            yield u,21,cost


@cache
def capacity(n, f, d):
    # f labels extending the same AP5 of pitch d. Covered intervals
    # touching at least two sites of the AP occupy a common span.
    length = n - f + 6
    while True:
        extensions = (length > 2*d) + (length > 6*d)
        midpoints = 0 if d % 2 else min(4, (length-1)//d)
        if length <= n - f + extensions + midpoints:
            break
        length -= 1
    single = max(d*d, d*(n-4*d))
    return single + (prices.stock(length,7) if length > d else 0)


@cache
def ordinary_max(n, f):
    return max(capacity(n,f,d) for d in range(1,1+(n-1)//4))


class Extensions:
    """Each six-set consists of an AP5 and one label."""
    def __call__(self, c, p):
        f = c.lost - 1
        # The first contact is x in the singleton intersection.
        # At (x,y) for y another quintuple site, exclude f-6 more.
        terms = []
        value = 0
        for e,a,b in ((max(0,f-6),1,1), (1,1,6), (1,4,6)):
            t,h = blocks.block(c.n,7,2,e,a,b)
            value += t
            terms.append((a,b,h))
        value -= blocks.saving(c.n,7,2,p,terms)
        return max(0, min(value, bands.lists(c,p,5,7,1,False)),
                   bands.lists(c,p,5,7,2,False),
                   bands.lists(c,p,5,7,3,False))

    def offers(self, c, L, J, w):
        f = c.lost - 1
        yield 21,15,prices.extra(c.n,7,21,15) - (10*f-40)


def extensions(n):
    method = Extensions()

    def visit(lo, hi, previous, bound):
        while bound and lo > ordinary_max(n,bound):
            bound -= 1
        if not bound:
            return 0
        c = bands.Case(n,7,5,7,7,bound+1,7,7,method)
        effort = 0 if hi-lo >= 32 else (3 if hi-lo < 4 else 2)
        if previous is not None:
            # The cap on W was shifted by a different allowance.
            previous = replace(previous, W=2**n)
        current = bands.remaining(c,lo,hi,effort,previous)
        if current is None:
            return 1
        assert lo < hi, (c,current)
        mid = (lo+hi)//2
        return (visit(lo,mid,current,bound) +
                visit(mid+1,hi,current,bound))

    high = prices.stock(n,7)
    return sum(visit(lo,min(high,lo+63),None,n-5) for lo in range(0,high+1,64))


def check(n):
    for method,lost in ((partial,n+6), (Core(),n+6), ('cross',8)):
        case = bands.Case(n,7,5,7,7,lost,7,7,method)
        remaining = bands.sweep(case,width=64,minimum=2,effort=2)
        assert not remaining, (case, remaining[:1])
    count = extensions(n)
    print('Seven', n, 'extension bins', count, flush=True)

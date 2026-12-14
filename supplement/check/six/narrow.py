"""The final six-site intersections. A chart is needed only after
the scalar counts and the conditional intrinsic prices have failed.
"""
from dataclasses import replace
from functools import cache
from math import gcd

from five import chart
from . import bands, seven


class Conditional:
    """Use a sharper catalogue for the remaining ordinary-count bins."""
    def __init__(self, plan, p, values):
        self.plan, self.p, self.values = plan,p,values

    def __call__(self, case, L):
        return bands.contact(self.plan,L)

    def offers(self, case, L, J, w):
        yield self.p,10,self.values[L]


def prepare(n, s, mode):
    middle = (mode == 'middle')
    edge = (mode == 'edge')
    a = bands.Case(n,6,6,6,s,common=s,method='split',
                   first=3 if middle else 2,last=4 if middle else 5)
    states = bands.sweep(a,64,4,2)
    if not states:
        return []
    p = 23 if edge else 15
    bill = 8*bands.deep(n,6,s) if edge else 0
    groups = [states[i:i+3] for i in range(0,len(states),3)]
    values = {}
    for group,d in zip(groups,seven.locate(n,6,p,10,groups,15 if edge else None)):
        for x in group:
            for j in range(x.lo,x.hi+1):
                values[j] = d + bill
    case = replace(a,method=Conditional(a,p,values))
    return [(case,y) for x in states if (y := bands.remaining(case,x.lo,x.hi,2,x))]


def initial(n):
    items = []
    modes = ('middle','edge') if n < 50 else ('all',)
    for s in (6,7):
        if (s == 6 and n < 60) or (s == 7 and 41 <= n < 62):
            for mode in modes:
                items.extend(prepare(n,s,mode))
    return items


@cache
def stock(n, c, z):
    """Ordinary and nonunit ceilings at a fixed real-span pivot.
    z = 6 discards the phase information.
    """
    return tuple(max(sum(j >= c for i in range(a,c+1,d)
                         for j in range(i+5*d,n,d))
                     for a in range(d) if z == 6 or (a-z) % gcd(d,6) == 0)
                 for d in range(1,1+(n-1)//5))


def narrow(case, x, c, z, bound=None):
    upper,*caps = stock(case.n,c,z)
    if x.lo + x.extra > upper:
        return None
    y = replace(x,ceilings=tuple(map(min,x.ceilings,caps)),
                J=x.J if bound is None else min(x.J,bound))
    return bands.remaining(case,y.lo,min(y.hi,upper-y.extra),2,y)


def includes(a,b):
    """A pair of candidates passing b must pass a for the coloring."""
    return (a.lo <= b.lo and a.lo+a.extra <= b.lo+b.extra and
            a.g+sum(max(v-u,0) for u,v in zip(a.ceilings,b.ceilings)) <= b.g)


def simplify(items):
    keep = []
    for x in sorted((v for _,v in items),key=lambda t:(t.lo,t.extra,t.g)):
        if not any(includes(t,x) for t in keep):
            keep.append(x)
    return keep


def color(n,c,z,items,limit,tries):
    unresolved = []
    calls = 0

    def visit(group,depth):
        nonlocal calls
        if not group:
            return
        if depth >= limit:
            unresolved.extend(group)
            return
        tests = simplify(group)
        J = chart.bound(n,6,6,c,z,tests,tries=tries+int(z<6 and depth>3))
        calls += 1
        rest = []
        for a,x in group:
            if x.J <= J:
                rest.append((a,x))
            elif y := narrow(a,x,c,z,J):
                rest.append((a,y))
        if not rest:
            return
        if group == rest and len(tests) == 1:
            unresolved.extend(rest)
        elif (len(rest)>1 and depth+1<limit and
              (group==rest or (depth>=1 and 4*len(group)<=5*len(rest)))):
            rest.sort(key=lambda pair: pair[1].lo)
            i = len(rest)//2
            visit(rest[:i],depth+1)
            visit(rest[i:],depth+1)
        else:
            visit(rest,depth+1)

    visit([(a,y) for a,x in items if (y := narrow(a,x,c,z))],0)
    return unresolved,calls


def check_order(n, trace=False):
    assert 39 <= n <= 61
    items = initial(n)
    total = 0
    for c in reversed(range((n+1)//2)):
        left,calls = color(n,c,6,items,4,0)
        if left:
            for z in range(6):
                final,count = color(n,c,z,left,9,1)
                assert not final, (n,c,z,final[0])
                calls += count
        total += calls
        if trace:
            print(n,c,len(items),len(left),calls,flush=True)
    print('Six-site intersections',n,'chart bounds',total,flush=True)
    return total

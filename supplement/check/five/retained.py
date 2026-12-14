"""The retained rows of length at least six, with original witnesses."""
from dataclasses import replace

from six import bands, narrow, seven
from . import middle


def regions(n,z,s,t,e,shared):
    a = 5-z
    rest = [(max(7,s),i,1,s) for i in range(1,t)] + [(s,i,1,6-t) for i in range(t,z)]
    if not shared:
        yield rest + [(min(max(e,s),n-z-2*a),z,a,a)]
    elif z == 3:
        yield rest + [(s,3,1,2),(s,4,1,1)]
    else:
        assert z == 2
        yield rest + [(s,2,1,3),(s,3,2,2)]
        yield rest + [(s,2,1,3),(s,3,1,3),(s,4,1,1)]


class Several:
    """At least two rows of size five, sharing a pair."""
    def __init__(self, z=0, low=2):
        self.z = z
        self.low = low
        self.g = {0:10,2:10,3:4,4:2}[z]
        self.bills = {}

    def offers(self,case,L,J,w):
        if L in self.bills:
            yield 15,10,self.bills[L]-4*max(0,case.lost-self.g)

    def __call__(self,case,L):
        n,s,T = case.n,case.s,case.lost
        # Two quintuples have overlap at least two. For s>6 start
        # with the common point. Only s=6 or 7 needs detailed blocks.
        if s > 7:
            bound = min(bands.contact(replace(case,k=k,method="split"),L)
                        - (T-10 if k==5 else 0) for k in (5,6))
            return max(0, bound)
        cap = 0
        for z in ([self.z] if self.z else [2,3,4]):
            g = {2:10,3:4,4:2}[z]
            for t in range(1, (2 if s>6 else z+1)):
                for shared in (False,True):
                    if shared:
                        if z == 4:
                            continue
                        high = n
                    else:
                        high = 6 if t == z else (n-z)//(5-z)
                    for e in range(self.low,min(high,T)+1):
                        if n == 38 and e < 7:
                            continue
                        for tail in regions(n,z,s,t,e,shared):
                            def u(k):
                                return middle.contact(n,6,2,L,[(k,0,1,s)] + tail)
                            price = min(u(6), u(5)-max(0,e-g))
                            cap = max(cap, price-2*(T-e))
        # Convert the estimate on 2C'-J to one on max(C',2C'-J).
        J = middle.upper(n,6,L,s,6,0,1)
        return max(cap,min(case.goal-L,(cap+J)//2))


def cases(n):
    high = 13 if n<=60 else 14 if n<=70 else 15
    for s in range(5,high+1):
        x = 21 if s == 5 else s
        if n != 38 or x > 6:
            yield bands.Case(n,6,5,5,s,x,s,5,'class')
        if s >= 6:
            if n != 38:
                yield bands.Case(n,6,5,6,s,1,s,6,'cross')
            yield bands.Case(n,6,5,6,s,n,s,6,Several())


def prepare(case):
    states = bands.sweep(case,64,4,2)
    if not states or case.n >= 50:
        return [(case,x) for x in states]
    groups = [states[i:i+3] for i in range(0,len(states),3)]
    values = {}
    for group,fee in zip(groups,seven.locate(case.n,6,15,10,groups)):
        for x in group:
            for j in range(x.lo,x.hi+1):
                values[j] = fee
    if isinstance(case.method,Several):
        case.method.bills = values
    else:
        case = replace(case,method=narrow.Conditional(case,15,values))
    return [(case,y) for x in states if (y := bands.remaining(case,x.lo,x.hi,2,x))]


def refine(n,c,z,items):
    """Reset the synthetic upper bound when the allowance is reduced."""
    def parts(a):
        if not isinstance(a.method,Several):
            yield a
            return
        assert a.s <= 7
        for size in (2,3,4):
            lo = 7 if n == 38 else 2
            for hi in (12,(n+1)//2+2,n if size < 4 else n-4):
                split = Several(size,lo)
                split.bills = a.method.bills
                yield replace(a,method=split,lost=hi)
                lo = hi+1
    out = []
    for a,x in items:
        for b in parts(a):
            for L in range(x.lo,x.hi+1):
                y = bands.remaining(b,L,L,3,replace(x,W=2**n))
                if y is not None:
                    out.append((b,y))
    return narrow.color(n,c,z,out,8,2)


def check(n, trace=False):
    assert 38 <= n <= 79
    items = [t for case in cases(n) for t in prepare(case)]
    total = 0
    for c in reversed(range((n+1)//2)):
        left,b = narrow.color(n,c,6,items,4,0)
        total += b
        if left:
            for z in range(6):
                final,b = narrow.color(n,c,z,left,9,1)
                total += b
                if final:
                    final,b = refine(n,c,z,final)
                    total += b
                assert not final, (n,c,z,final[0])
        if trace:
            print('Retained',n,c,len(items),len(left),total,flush=True)
    print('Retained',n,len(items),total,flush=True)

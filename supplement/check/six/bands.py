"""Integer consequences of a prefix and a bin for the ordinary count."""
from dataclasses import dataclass
from functools import cache
from math import comb
from common import blocks
from five import native, marks
from large.labels import upper
from . import prices, holes, raises


@dataclass(frozen=True)
class Case:
    n: int
    k: int             # lower size limit on the charged subfamily
    a: int             # size of a shortest original member, or zero when unused
    r: int             # all sites but at most one have an omitter through r
    s: int             # upper bound for the size of a shortest omitter at every site
    lost: int = 0      # allowance for members outside the charged subfamily
    common: int = 0    # one common site below this threshold
    pair: int = 0      # a common pair below this threshold
    method: str = 'none'
    first: int = 0     # optional restricted range of distinguished overlap sizes
    last: int = 0

    @property
    def goal(self):
        return prices.target(self.n) - self.lost


def lists(case, L, x, y, z, distinguished):
    """All schedules cover the charged family and its ordinary intervals."""
    n, k, r, s = case.n, case.k, case.r, case.s
    assert 1 <= z < min(x,y) and max(x,y) <= r <= s
    if case.common > r:
        # Take the point common through r first. Thereafter the size
        # rises and each omitting witness through r loses that point.
        later = max(k, case.common)
        plans = [((k,s),) + ((later,r-1),)*(z-1)]
    else:
        later = k
        if distinguished:
            # The initial maximal support class has size t < z.
            plans = [((k, s if t == 1 else r),)*t + ((k,r-t),)*(z-t)
                     for t in range(1,z)]
        else:
            plans = [((k,s),)*z]
    return max(native.cost(n,k,2,L,row,(later,x-z,y-z)) for row in plans)


def at_overlap(case, z, L):
    return lists(case, L, case.a, case.a, z, True)


def contact(case, L):
    k, a, r = case.k, case.a, case.r
    if callable(case.method):
        return case.method(case, L)
    if case.method == 'none':
        return 2 ** (case.n + 1)
    if case.method == 'cross':
        # A shortest row and a witness through r missing a site of it.
        return max(lists(case,L,a,r,z,False) for z in range(1,a))
    if case.method == 'class':
        # Two minima in the absence of a distinguished intersection.
        return max(lists(case,L,a,a,z,False)
                   for z in range(1, 2 if case.common > r else a//2+1))
    if case.method == 'edge':
        # Some distinguished overlap, but none at sizes 3 through a-2.
        return max(at_overlap(case, z, L) for z in (2,a-1))
    assert case.method == 'split'
    return max(at_overlap(case, z, L) for z in
               range(case.first or 2, (case.last or (a-1))+1))


@cache
def stock_vector(n, k):
    return tuple(prices.stock((n-1)//d+1,k)
                 for d in range(2, 1+(n-1)//(k-1)))


@cache
def caps(n, k, s, r, p, w, h):
    full = stock_vector(n, k)
    assert n >= 2*max(k, r) and s >= r and w >= 0
    if not w:
        return full
    return tuple(v - native.pitch(n, k, max(k,r), max(k,s), p, w, d, h)
                 for d,v in enumerate(full,2))


@cache
def deep(n,k,s):
    d = (n-2)//(k-2)
    return max((s*(s-1)+(k-1)*(k-2))*(s-1)//(s-2), (s+1)*d, 2*(k-1)**2+d)


def slots(n,k,s,largest):
    if largest < 2:
        return s + (k-1)**2
    return sum((n-i-j-2)//(k-2) for i in range(k)
               for j in range(s if i == 0 else k-1))


@cache
def debit(n,k,p,q):
    top = next(x for x in (49,61,72,79) if x >= n)
    return prices.extra(top, k, p, q)


PRICES = {
    6: (), 7: ((21,15),), 8: ((32,21),(33,21)), 9: ((40,28),(42,28)),
    10: ((54,36),), 11: ((67,45),)
}


def offers(case, L, J, w):
    """Each offer (p,q,E) pays the crooked prices less debit E."""
    if hasattr(case.method, "offers"):
        yield from case.method.offers(case, L, J, w)
    n, k, s = case.n, case.k, case.s
    for p,q in PRICES[k]:
        yield p,q,debit(n,k,p,q)

    for t in range(k+1, min(11,case.common)+1):
        for p,q in PRICES[t]:
            if k in (6,7):
                root = blocks.block(n,k,2,0,1,s)[0]
                bill = raises.price(n,k,p,q,root)
            elif k == 8 and (p,q) == (40,28):
                bound = (comb(n-1,2) + holes.gamma(n,8))//5
                bill = debit(n,8,33,21) + 7*bound
            else:
                continue
            yield p,q,debit(n,t,p,q) + bill

    for t in range(k+1,min(11,case.pair)+1):
        for p,q in PRICES[t]:
            bill = p*(n-2)
            if k == 7:
                bill = min(bill, (p-15)*(n-2) + debit(n,7,21,15))
            yield p,q,debit(n,t,p,q)+bill

    if case.method not in ('split','edge') or case.r != k or case.a != k or k not in (7,8):
        return
    # An overlap not under consideration in a case is still possible
    # elsewhere. Only a proved strict exclusion bounds the population.
    possible = [z for z in range(2,k) if at_overlap(case,z,L) >= w]
    if case.method == 'edge':
        possible = [z for z in possible if z in (2,k-1)]
    all_rows = large = 2**n
    for z in (1,2):
        if not any(h > z for h in possible):
            all_rows = min(all_rows, slots(n,k,s,z))
        if not any(z < h < k-1 for h in possible):
            large = min(large, slots(n,k,s,z))
    if not any(2 < h < k-1 for h in possible):
        large = min(large, deep(n,k,s))
    if k == 8:
        yield 40,28,debit(n,8,33,21)+7*min(all_rows,large+J)+debit(n,9,40,28)
    if k == 7:
        for p in (32,33):
            bill = min((p-21)*all_rows, (p-21)*large + 6*J)
            yield p,21,debit(n,7,21,15)+bill+debit(n,8,p,21)


def tariff(case, low, high, J, w, extra, ceilings, feedback):
    """Infer a nonunit floor, above the sum of caps on contradiction."""
    n, k = case.n, case.k
    required = 0
    for p,q,debit_cost in offers(case, low, J, w):
        v = p*(case.goal + extra) - prices.available(n) - (p-q)*J - debit_cost
        v -= prices.ord_pr(n,k,low+extra,high+extra,p)
        for rate in (range(p,-1,-1) if feedback else (p,)):
            u = v - sum(prices.stock_pr(n,k,rate,d,x)
                        for d,x in enumerate(ceilings,2))
            if u <= 0:
                continue
            if rate == p:
                return sum(ceilings)+1
            required = max(required, 1+(u-1)//(p-rate))
    return required


@dataclass(frozen=True)
class State:
    lo: int
    hi: int
    J: int
    w: int
    W: int
    g: int
    ceilings: tuple
    extra: int


def remaining(case,L,H,effort=2,initial=None,trace=False):
    """None means excluded. Reusing a state only tightens the same case."""
    n,k,a,r,s = case.n,case.k,case.a,case.r,case.s
    assert 6 <= k <= 9 and 37 <= n <= 79 and 1 <= r <= s <= 15
    assert 0 <= L <= H <= prices.stock(n,k)
    total = case.goal
    W = contact(case,L)
    if initial is None:
        g = w = h = 0
        J = 2**n
        A = stock_vector(n,k)
    else:
        assert initial.lo <= L <= H <= initial.hi
        W = min(W, initial.W)
        g,w,h,J,A = initial.g, initial.w, initial.extra, initial.J, initial.ceilings
    # Any fixed number of repetitions is valid.
    for turn in range((1,3,6,9)[effort]):
        if g > sum(A):
            return None
        previous = (J,w,g,A,h)
        b = max(k,case.pair)
        for selected in set((k, b)):
            short = n-2 if selected > k else 0
            J = min(J, short+upper(n,k,L,s,selected,g,1))
            if effort >= 2 and L:
                J = min(J, short+upper(n,k,L,s,selected,g,4))
        v = total-H-sum(A)
        w = max(w,v,2*v-J)
        if w > W:
            return None
        g = max(g,total-H-min(W,(W+J)//2))
        if g > sum(A):
            return None
        if effort >= 3 and k <= 7 and 8*L > (n+1)**2:
            common = min(9, max(k, case.common))
            U,V = marks.profile(n,k,L,5,common)
            W = min(W,U)
            if W < w or V < (k-4)*w+2*v:
                return None
            g = max(g,total-H-min(W,(W+J)//2,
                                  (V-(k-4)*w)//2,(V+(k-4)*J)//(2*k-6)))
            if g > sum(A):
                return None
        if effort >= 2 and L and w and 3*L > prices.stock(n,k):
            step = 1 if effort == 3 else 5
            h = max(h, holes.raw(n,k,L,w,step)-comb(k,2))
            if h + L > prices.stock(n,k):
                return None
        g = max(g,tariff(case,L,H,J,w,h,A,effort>=1))
        if g > sum(A):
            return None
        if trace:
            print(turn,L,H,J,w,W,g,A,h,flush=True)
        if turn >= 1 and (J,w,g,A,h) == previous:
            break
        if turn+1 < (1,3,6,9)[effort] and w:
            A = tuple(map(min,A,caps(n,k,s,r,L,w,h)))
    return State(L,H,J,w,W,g,A,h)


def sweep(case, width=16, minimum=1, effort=2, report=False):
    """Partition ordinary counts. Reopen a bin only if coarser bounds fail."""
    n,k = case.n,case.k
    maximum = prices.stock(n,k)
    result = []
    def visit(lo,hi,parent):
        size = hi-lo+1
        power = effort if size <= min(32,width) else 0
        state = remaining(case,lo,hi,power,parent)
        if state is None:
            return
        if size <= minimum:
            result.append(state)
            return
        mid = (lo+hi)//2
        visit(lo,mid,state)
        visit(mid+1,hi,state)
    for lo in range(0,maximum+1,width):
        visit(lo,min(maximum,lo+width-1),None)
    if report:
        print(case, len(result), result[:1], flush=True)
    return result

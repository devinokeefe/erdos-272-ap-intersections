"""Pair and vertex bounds used in the large-order calculation."""
from functools import lru_cache
from itertools import accumulate
from math import comb, isqrt

from common import blocks, grids
from large import labels


def cache(function):
    return lru_cache(60000)(function)


def tri(x):
    return x*(x+1)//2 if x > 0 else 0


@cache
def stock(n, k):
    """Intervals of length at least k through one point."""
    return tri(n-k+1)-tri(n//2-k+1)-tri((n-1)//2-k+1)


@cache
def genuine(n, m):
    return sum(stock((n-1)//d+1,m) for d in range(2,(n-1)//(m-1)+1))


@cache
def through(n, m, a):
    """Nonunit genuine rows of size < a, all through a common pair."""
    if m >= a:
        return 0
    scores = [0]*n
    for d in range(2, (n-1)//(m-1)+1):
        L = (n-1)//d+1
        for g in range(1,min(a-1,L)):
            scores[g*d] += sum(min(j-g,L+1-j) for j in range(max(m,g+1),min(a,L+1)))
    return max(scores)


def ordinary_max(n,m,a):
    return stock(n,a)+sum(min(k-1,n+1-k) for k in range(m,a))


@cache
def nonunit_max(n,m,a):
    return min(genuine(n,m),genuine(n,a)+through(n,m,a))


# Use the same finite corrections on several consecutive orders.
BOARDS = [95, 110, 130, 150, 180, 210, 245, 270, 325, 380, 450, 530, 700, 999]


def ambient(n):
    return next(x for x in BOARDS if x>=n)


@cache
def extras(N,q):
    """Running sums of maximal corrections at a site. Only gaps
    through floor((N-1)/2) can occur twice at the same site.
    """
    half = (N-1)//2
    vals = [max(blocks.adjustments(N,g,q,0).values()) for g in range(1,N)]
    vals = sorted(vals+vals[:half], reverse=True)
    return tuple(accumulate(vals,initial=0))


@cache
def charge(n,m,q,e,a,b):
    """Tuple (charge, grant) for a disjoint pair of lists."""
    assert m >= 4 and q >= 1 and e >= 0 and min(a,b) >= 1 and m+e+a+b <= n
    N = ambient(n)
    if m >= 5:
        return blocks.block(N,m,q,e+N-n,a,b)
    x = extras(N,q)
    return a*b*(n-e-2)+min(a*x[b],b*x[a]), 2


@cache
def first(n,m,q,e,a,b):
    """First-hit bound including the sites previously skipped."""
    x = extras(ambient(n),q)
    return a*b*(2*n-2*e-a-b-2)//2 + min(a*x[b],b*x[a])


@cache
def single(n,m,q,e,a,b):
    if not min(a,b):
        return 0
    return min(first(n,m,q,e,a,b), charge(n,m,q,e,a,b)[0])


@cache
def lists(n,m,q,p,terms):
    """A disjoint partition of owners. Each interval must also be assignable."""
    amounts = []
    prices = []
    for e,a,b in terms:
        v,h = charge(n,m,q,e,a,b)
        amounts.append(v)
        prices.append((a,b,h))
    gross = sum(single(n,m,q,*item) for item in terms)
    if p==0 or m == 4:
        return gross
    return min(gross, sum(amounts)-blocks.saving(ambient(n),m,q,p,tuple(prices)))


def chain(r,s,z):
    """Blocks for ordered contacts at z sites of a transversal."""
    return tuple((i,1,s if i==0 else r-1) for i in range(z))


@cache
def vertex(n,m,s,q):
    return single(n,m,q,0,1,s)


@cache
def overlap(n,m,r,s,p,q,t,k,z):
    """Two witnesses of sizes at most t,k intersect in z sites.

    The intersection may be a transversal of the short prefix
    (ordered), or a short row can avoid it (missing). The direct
    estimate needs neither alternative.
    """
    assert 1 <= z < min(t,k)
    a,b = t-z,k-z
    rest = ((z,a,b),)
    direct = lists(n,m,q,p,chain(s+1,s,z)+rest)
    ordered = lists(n,m,q,p,chain(r,s,z)+rest)
    missing = lists(n,m,q,p,((0,z,r),)+rest)
    for u,v in ((a-1,b),(a,b-1)):
        last = ((z+1,u,v),) if min(u,v)>0 else ()
        missing = min(missing,lists(n,m,q,p,chain(r,s,z+1)+last))
    return min(direct,max(ordered,missing))


@cache
def total(n,m,M,r,s,p,q):
    """The charged rows have minimum m. The original family has a
    row of size at most M, and r,s bound its two prefix thresholds.
    """
    assert 4 <= m and 4 <= M <= r <= s and M+s+m <= n
    return min(lists(n,m,q,p,chain(r,s,M)),
               max(overlap(n,m,r,s,p,q,M,r,z) for z in range(1,min(M,r-1))))


@cache
def cheap_label(n,m,p,s,k):
    """A less expensive relaxation of the one-deletion bound."""
    assert 4 <= m <= k <= n and k>=5
    f = labels.local()
    D = (n-1)//(k-2)
    return (D//2 + f.excess(n,m,p,s,k,0)
            + sum(f.broad(n,m,p,d) for d in range(1,D+1)))


@cache
def loose(q):
    vals=sorted((grids.rough(g,q) for g in range(1,1000) for _ in range(2)),reverse=True)
    return tuple(accumulate(vals,initial=0))


@cache
def easy(n,k,M,b,s,q):
    assert 4<=M<=b<=s and M+s<=n and 4<=k<=n<=999
    prem=loose(q)
    def one(a,i):
        return a*(n-2-i)-a*(a-1)//2+prem[a]
    return one(s,0)+sum(one(b-1,i) for i in range(1,M))


@cache
def common(n,k,M,b,L,s,p,q):
    """Charge the common site first. All later groups have size floor L."""
    assert 4<=M<=b<L<=s<n and 4<=k<=b and M+b+L<=n and 1+s+k<=n
    def assess(terms):
        tested=[(k if e==0 else L,e,a,d) for e,a,d in terms]
        gross=sum(single(n,j,q,e,a,d) for j,e,a,d in tested)
        if k<5 or not p:
            return gross
        caps=tuple(charge(n,j,q,e,a,d) for j,e,a,d in tested)
        widths=tuple((a,d,h) for (_,_,a,d),(_,h) in zip(tested,caps))
        return min(gross,sum(v for v,_ in caps)-
                   blocks.saving(ambient(n),k,q,p,widths))
    chain0=chain(b,s,M)
    alternatives=(assess(chain0[:z]+((z,M-z,b-z),))
                  for z in range(1,min(M,b-1)))
    return min(assess(chain0),max(alternatives))

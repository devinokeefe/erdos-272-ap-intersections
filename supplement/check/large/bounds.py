"""The order, threshold and ordinary-stock boxes and their valid prices."""
from functools import lru_cache
from math import comb
from typing import NamedTuple

from large import profiles as pr, labels, triples, near, root, tight, two, sites
from four import tariff


def ceiling(n):
    return 1+n*(n-1)//2+(n-1)//4


class Box(NamedTuple):
    n: int  # work on this many sites, possibly padded at the end
    m: int  # lower minimum
    M: int  # upper minimum
    a: int  # first loss of a common pair
    b: int
    l: int  # first loss of a common site
    s: int
    p: int  # ordinary rows
    h: int
    g: int  # nonunit rows
    G: int

    def trimmed(self):
        n,m,M,a,b,l,s,p,h,g,G = self
        a=max(a,m)
        b=min(b,s)
        l=max(l,a)
        M=min(M,b)
        if m>M or a>b or l>s:
            return None
        h=min(h,pr.ordinary_max(n,m,a))
        G=min(G,pr.nonunit_max(n,m,a))
        if p>h or g>G:
            return None
        return Box(n,m,M,a,b,l,s,p,h,g,G)

    def split(self, index, point):
        assert index in (1,3,5,7,9) and self[index] <= point < self[index+1]
        x,y=list(self),list(self)
        x[index+1]=point
        y[index]=point+1
        return Box(*x).trimmed(),Box(*y).trimmed()


def initial(n,m,M,s):
    return Box(n,m,M,m,s,m,s,0,n*n,0,n*n).trimmed()


LAST=31


@lru_cache(None)
def columns(m,a,l):
    # Only a and l may further split the last size class.
    sizes=set(range(m,LAST+1))|{m,a,l}
    return tuple((t,j) for t in sorted(sizes) for j in range(1,min(t-2,5)+1))


@lru_cache(None)
def intrinsic(t,j):
    return tariff.native(t,j)  # The last entry applies to every size from 31 on.


@lru_cache(80000)
def short(n,m,u):
    return (pr.ordinary_max(n,m,u)-pr.stock(n,u),pr.through(n,m,u))


def price(box,key,facts=None):
    """Right side in a sum over crooked rows, ordinary excess and
    nonunit excess. See coefficients() for the corresponding left side.
    """
    n,m,M,a,b,l,s,p,h,g,G=box
    k,*pars=key
    if k==0:
        assert key in ((0,0),(0,1))
        return G-g if pars[0] else h-p
    if k==23:
        x,q=pars
        assert m<=x<=min(a,LAST) and 1<=q<=5
        p0=max(0,p-pr.ordinary_max(n,m,x)+pr.stock(n,x))
        return pr.common(n,x,M,b,l,s,p0,q)
    if k==19:
        from five.marks import profile
        x,p0,L,step,mode=pars
        assert 5<=x<=a and m<=x<=9 and x<=L<=max(x,min(l,9)) and mode in (0,1)
        assert n<=200 and 0<=p0<=max(0,p-pr.ordinary_max(n,m,x)+pr.stock(n,x))
        return profile(n,x,p0,step,L)[mode]
    if k in (17,18,24):
        return sites.bound(box,key)
    if k==20:
        return tight.catalogue(box,key,facts or {})
    if k in (13,21):
        return tight.income(box,key,facts or {})
    if k in (16,25):
        t,j=pars
        test=tight.sparse if k==16 else tight.classes
        value=test(box,t,j,facts or {})
        assert value is not None
        return value
    if k==12:
        mode,=pars
        assert mode in (0,1,2)
        return root.bounds(n,m,l,s)[mode]-(mode!=2)*p-(mode!=1)*g
    if k==9:
        x,q,w=pars
        assert m<=x<=LAST and 1<=q<=5 and 1<=w<=q*n*n
        return w-1
    if k==11:
        q,=pars
        assert 1<=q<=5 and s<n
        return s*(n-2)-s*(s-1)//2+pr.loose(q)[s]
    if k==8:
        x,q=pars
        assert m<=x<=LAST and 1<=q<=5
        # One omitter for the first site, a shorter list for each subsequent site.
        return pr.easy(n,x,M,b,s,q)
    if k==7:
        u,q=pars
        assert m<=u<=LAST and 1<=q<=5
        p0=max(p-pr.stock(n,m)+pr.stock(n,u),0)
        return pr.total(n,u,M,b,s,p0,q)
    if 1 <= k <= 3:
        q,=pars
        assert 1<=q<=5
        if k==1:
            return pr.total(n,m,M,b,s,p,q)
        if k==2:
            return n-2+(0 if q==1 else pr.extras(pr.ambient(n),q)[1])
        return pr.vertex(n,m,s,q)
    if k==26:
        x,start=pars
        assert facts and max(m,5)<=x<=LAST
        credit=max(0,facts.get(('holes',a),0)-comb(a,2))
        return labels.occupied(n,m,p,s,x,g,start,credit)
    if k==4:
        u,level=pars
        assert max(m,5)<=u<=LAST
        if level<0:
            return pr.cheap_label(n,m,p,s,u)
        return labels.upper(n,m,p,s,u,g,level)
    if k==5:
        u,H,v,weighted=pars
        assert m<=u<=LAST and 2<=v<=4 and weighted in (0,1)
        assert (u<=H<LAST) or H==0
        p0=max(p-pr.stock(n,m)+pr.stock(n,u),0)
        return near.cap(n,u,p0,v,H or n)[weighted]
    if k==6:
        u,v,C=pars
        return triples.affine(n,m,u,v)-p*u-g*v+triples.refund(n,m,C)
    if k==10:
        x,u,v,C=pars
        assert m<=x<=a
        p0,g0=short(n,m,x)
        return triples.affine(n,x,u,v)-(p-p0)*u-(g-g0)*v+triples.refund(n,m,C)
    raise AssertionError(key)


@lru_cache(60000)
def coefficients(m,a,l,key):
    kinds=columns(m,a,l)
    category,*pars=key
    if category==0:
        return (0,)*len(kinds)+(1-pars[0],pars[0])
    if category==19:
        x,_,_,_,mode=pars
        def amount(t,j):
            if t<x:
                return 0
            return min(j,2) if mode==0 else 2+(x-4)*min(j,2)
        return tuple(amount(t,j) for t,j in kinds)+(0,0)
    if category==18:
        q,u,v=pars
        def weight(t,j):
            cost=q*(2+min(2,j))
            return cost if t<l else min(cost,4*min(j,q))
        return tuple(weight(t,j) for t,j in kinds)+(u,v)
    if category==24:
        q,u,v=pars
        return tuple(min(j,q) for t,j in kinds)+(u,v)
    if category==17:
        q,u,v=pars
        return tuple(q if t<l else min(j,q) for t,j in kinds)+(u,v)
    if category==20:
        x,u,v,d,c=pars
        return tuple(max(intrinsic(t,j),(c if j==1 else d) if t>=x else 0)
                     for t,j in kinds)+(u,v)
    if category in (13,21):
        x,u,v,C,low,high=pars
        def pay(t,j):
            if j==1:
                return min(C-101,comb(t-1,2)) if C>100 else min(C,triples.target(t-1))
            if low and j==2 and low<=t-2<=high:
                return two.fee(t-2,2)
            return 0
        return tuple(max(intrinsic(t,j),pay(t,j)) for t,j in kinds)+(u,v)
    if category in (16,25):
        x,h=pars
        return tuple(int(t==x and j>=h) for t,j in kinds)+(0,0)
    if category==12:
        mode,=pars
        return tuple(int(t<l and mode!=2) for t,j in kinds)+(int(mode!=2),int(mode!=1))
    if category==11:
        q,=pars
        return tuple(min(q,j) if t<l else 0 for t,j in kinds)+(0,0)
    if category in (7,8,9,23):
        u,q=pars[:2]
        return tuple(min(q,j) if t>=u else 0 for t,j in kinds)+(0,0)
    if category in (1,2,3):
        q,=pars
        limit=(None,None,a,l)[category]
        return tuple(min(j,q) if not limit or t<limit else 0 for t,j in kinds)+(0,0)
    if category in (4,26):
        u,_=pars
        return tuple(int(t>=u and j==1) for t,j in kinds)+(0,0)
    if category==5:
        u,H,v,weighted=pars
        return tuple((j if weighted else 1) if t>=u and (not H or t<=H) and j<=v else 0
                     for t,j in kinds)+(0,0)
    if category in (6,10):
        u,v,C=pars[-3:]
        return tuple(max(intrinsic(t,j),min(C,triples.target(t-1)) if j==1 else 0)
                     for t,j in kinds)+(u,v)
    raise AssertionError(key)


def evaluate(box, weights, extra=(), facts=None):
    """Return the integral population cap from a positive combination."""
    n,m,M,a,b,l,s,p,h,g,G=box
    costs=[0]*(len(columns(m,a,l))+2)
    bill=0
    for key,multiplier in weights:
        assert multiplier>0 and all(type(x) is int for x in (*key,multiplier))
        assert key[0]!=9 or key==extra
        bill+=multiplier*price(box,key,facts)
        for i,v in enumerate(coefficients(m,a,l,key)):
            costs[i]+=multiplier*v
    low=min(costs)
    if bill<0:
        return 0
    assert low>0
    return p+g+bill//low

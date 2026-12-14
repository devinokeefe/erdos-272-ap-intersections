"""The fifth layer at orders 34..79. Bounds using a distinguished pair
of quintuples and the common site in the prefix preceding s.
"""
from dataclasses import dataclass, replace
from functools import cache, lru_cache
from math import comb
from common import blocks, grids
from large.labels import upper
from six import bands, prices, holes
from . import marks, native


def contact(n,k,q,p,parts):
    """Parts (lower size, exclusions, list 1, list 2)."""
    total = 0
    terms = []
    for m,e,a,b in parts:
        t,h = blocks.block(n,m,q,e,a,b)
        total += t
        terms.append((a,b,h))
    return total - blocks.saving(n,k,q,p,terms)


def plans(r,l,s):
    # l <= s_actual <= s. When using a common site h take it first.
    for z in range(2,5):
        tail = [(l if l>r else 5,z,5-z,5-z)]
        if l > r:
            yield [(5,0,1,s)] + [(l,i,1,r-1) for i in range(1,z)] + tail
        else:
            assert r == l == s
            for a in range(1,z):
                yield [(5,i,1,r if i<a else r-a) for i in range(z)] + tail


def repeat_plans(l,s):
    # Two repeated AP4s meeting in one or two sites, at r=5.
    for z in (1,2):
        yield ([(5,0,1,s)] + [(l,i,1,4 if l>5 else 5) for i in range(1,z)] +
               [(l,z,4-z,4-z)] + [(l,4,1,1)]*2)


@cache
def through(n):
    """Number of four-term APs through a point."""
    return max(sum(max(0,min(x//d,3)+min((n-1-x)//d,3)-2)
                   for d in range(1,1+(n-1)//3)) for x in range(n))


@cache
def stars(n):
    """Union sizes for AP4s at a point with up to five prescribed spokes."""
    best = [0]*6
    for x in range(n):
        masks = [0]*n
        m = 0
        for d in range(1,1+(n-1)//3):
            for i in range(4):
                u = x-i*d
                if 0 <= u <= n-1-3*d:
                    for j in range(4):
                        if i != j:
                            masks[u+j*d] |= 1 << m
                    m += 1
        options = sorted(set(masks)-{0}, key=int.bit_count, reverse=True)
        # Enforce increasing indices and prune by the largest current size.
        def visit(start,chosen,mask):
            v = mask.bit_count()
            for i in range(chosen,6):
                best[i] = max(best[i],v)
            if chosen == 5:
                return
            for i in range(start,len(options)):
                k = options[i].bit_count()
                if all(v + j*k <= best[chosen+j] for j in range(1,6-chosen)):
                    return
                if options[i] & ~mask:
                    visit(i+1,chosen+1,mask | options[i])
        visit(0,0,0)
    return tuple(best)


@cache
def quota(n,l,s):
    # 2C - J_6 need only be priced separately when the two repeated
    # supports case is absent. At most two AP4s through h can repeat.
    if l > 5:
        return n-4+min(6*s,through(n))
    M = stars(n)
    return max(a*M[5]+(z-a)*M[5-a]+(5-z)*M[5-z]
               for z in range(2,5) for a in range(1,z))


@cache
def heavy(n,l,s):
    """Upper bound on 2C-J6 for one or two heavy supports."""
    # A group missing a support with f labels is assigned the very
    # labels. All its rows have size at least six.
    for k in range(5,n):
        for g in range(1,1+(n-1)//k):
            assert all(grids.base(n,g,2,D,k) <= 0 for D in grids.ideals(g))
    if l == 5:
        M = stars(n)
        one = M[5]+3*M[4]+7
        two = 3*M[5]+M[1]+3
    else:
        one = min(6*s,through(n))+4
        two = one-4
    A = [(5,0,1,s)] + [(l,i,1,4) for i in range(1,4)]
    B = [(5,0,1,s)] + [(l,i,1,5 if l==5 else 4) for i in (1,2)] + [(l,3,1,1)]
    return max(contact(n,5,2,0,A)+n-3+one,
               contact(n,5,2,0,B)+2*(n-3)+two)


@dataclass(frozen=True)
class Task:
    n: int
    r: int
    l: int
    s: int
    mode: str    # 'plain', 'repeated', 'other'

    def __post_init__(self):
        assert 34 <= self.n <= 79 and self.r == 5 <= self.l <= self.s <= 15
        assert self.l > self.r or self.l == self.s
        assert self.mode in ('plain', 'repeated', 'other')

    @property
    def goal(self):
        return prices.target(self.n) - int(self.n <= 36)


@lru_cache(200000)
def limits(t,p):
    n,r,l,s = t.n,t.r,t.l,t.s
    W = max(contact(n,5,2,p,row) for row in plans(r,l,s))
    C = W
    # E bounds 2C-J6. J6 counts only sizes at least six.
    if t.mode == 'repeated':
        W = min(W,max(contact(n,5,2,p,row) for row in repeat_plans(l,s)))
        C = min(C,max(contact(n,5,1,p,row) for row in repeat_plans(l,s)))
    E = 10**8
    if t.mode == 'other':
        Q = quota(n,l,s)
        E = max(W + Q + 18 if l == 5 else W + Q - (n-4) + 8, heavy(n,l,s))
        if l > 5:
            E = min(E,W+Q)
    return W,C,E


def rect(a,b,w):
    """Number of points in [0,a] x [0,b] with i+j+1 >= w."""
    if min(a,b)<0:
        return 0
    T = native.tri
    return (a+1)*(b+1)-T(w-1)+T(w-2-a)+T(w-2-b)-T(w-3-a-b)


@cache
def bare(n,d,c,l):
    return max(rect((c-u)//d,(n-1-u)//d-(c-u+d-1)//d,l-((c-u)%d!=0))
               for u in range(d))


def rooted(n,d,h,c,l):
    w = (c-h+d-1)//d
    b = (n-1-h)//d-w
    return rect(h//d,b,5-w), rect((c-h)//d-1,b,l-((c-h)%d!=0))


@cache
def places(n,l):
    """Positions h<=c, reduced by dominance."""
    rows = []
    for h in range(n):
        for c in range(h,n):
            R,O = rooted(n,1,h,c,l)
            A = tuple(max(bare(n,d,c,l),sum(rooted(n,d,h,c,l)))
                      for d in range(2,1+(n-1)//4))
            rows.append((R+O,O,R,A,c-h))
    out = []
    for e in sorted(set(rows),key=lambda e:(e[0],-e[4]),reverse=True):
        if not any(e[1]<=b and e[2]<=a and e[4]>=d and all(x<=y for x,y in zip(e[3],F))
                   for _,b,a,F,d in out):
            out.append(e)
    return out


@cache
def cover(n,d):
    """Pairs at h preempted by R intervals of length >=5 containing h,c."""
    S = prices.stock(n,5)
    low = [10**8]*(S+1)
    low[0] = 0
    for a in range(n-d):
        for b in range(d,n-a):
            v = rect(a,b-d,5-d)
            if v:
                t = comb(a,2)+comb(b,2)-max(0,b-max(d,4)+1)
                if not d:
                    t -= max(0,a-3)
                low[v] = min(low[v],t)
    for i in range(S-1,0,-1):
        low[i] = min(low[i],low[i+1])
    return tuple(i+x for i,x in enumerate(low))


@cache
def later(n,r,l,p,repeated):
    if repeated:
        return max(contact(n,l,2,p,row[1:]) for row in repeat_plans(l,l))
    return max(contact(n,l,2,p,row[1:]) for row in plans(r,l,l))


@lru_cache(5000)
def positions(n,r,l,s,p):
    D = comb(n-1,2)+holes.gamma(n,5)
    out = []
    for total,O,R,A,d in places(n,l):
        if total < p:
            continue
        a = max(0,p-O)
        b = max(0,p-R)
        D0 = D-cover(n,d)[a]
        wh = native.cost(n,5,2,a,((5,s),))
        ch = native.cost(n,5,1,a,((5,s),))
        wy = later(n,r,l,b,False)
        wy2 = later(n,r,l,b,True)
        out.append((total,A,D0,wh,ch,wy,wy2,sum(A)))
    return tuple(out)


def local(t,p,u,J,Z,g,w,A):
    """Return floors on G_nonunit and C. Z bounds J_l."""
    n,r,l,s = t.n,t.r,t.l,t.s
    total = 0
    needed = 10**8
    tags = sum((n-1)//b for b in (3,6,8,10,12))
    Q = n-4+through(n)
    for size,a,D,wh,ch,wy,wy2,maxg in positions(n,r,l,s,p):
        if g > maxg:
            continue
        cap = sum(min(x,y) for x,y in zip(A,a))
        if g > cap:
            continue
        P = min(u,size)
        X = min(ch,wh,(wh+J)//2,D//3,(D+J)//4)
        def score(Wy,V):
            if w > wh+Wy:
                return -1
            Y = min(Wy,(Wy+Z)//2)
            return min(V+Y,(wh+Wy+J)//2,(D+Wy+J+2*Y)//4)
        C = -1
        if t.mode != 'repeated':
            C = score(wy,min(X,(D+tags+Q)//4))
        if t.mode != 'other':
            C = max(C,score(min(wy,wy2),X))
        if t.goal-P-cap > C:
            continue
        needed = min(needed,t.goal-P-C)
        total = max(total,P+cap)
    return needed,t.goal-total


@cache
def offers(n,l,s):
    H = blocks.block(n,5,1,0,1,s)[0]
    W = blocks.block(n,5,2,0,1,s)[0]
    D = comb(n-1,2)+holes.gamma(n,5)
    items = []
    for t in range(7,min(l,11)+1):
        for p,q in bands.PRICES[t]:
            for a in (0,p-q):
                x,y = p-4-a,p-6
                assert 2*x>=y
                root = max((2*x-y)*min(H,w,(D-w)//2)+(y-x)*w for w in range(W+1))
                items.append((p,q,a,bands.debit(n,t,p,q)+root))
    return items


def price(t,L,H,A,J,h,Z):
    n = t.n
    for p,q,a,debit in offers(n,t.l,t.s):
        v = p*(t.goal+h)-prices.available(n)-a*J-(p-q-a)*Z-debit
        v -= prices.ord_pr(n,5,L+h,H+h,p)
        if v > sum(prices.stock_pr(n,5,p,d,x) for d,x in enumerate(A,2)):
            return False
    return True


@lru_cache(300000)
def label(n,s,L,m,g,effort):
    v = upper(n,5,L,s,m,g,1)
    if effort>=2 and L and 4*(m-2)<=n-1:
        v = min(v,upper(n,5,L,s,m,g,4))
    return v


def trial(t,L,H,effort,parent=None,J6=10**8):
    n,r,s,l = t.n,t.r,t.s,t.l
    W,C,E = limits(t,L)
    if parent is None:
        w = h = g = v = 0
        J = 10**8
        A = bands.stock_vector(n,5)
    else:
        assert parent.lo <= L <= H <= parent.hi
        w,h,g,J,A = parent.w,parent.extra,parent.g,parent.J,parent.ceilings
        W = min(W,parent.W)
        v = 0
    for j in range((1,3,5,8)[effort]):
        if g > sum(A):
            return None
        old = (w,h,g,J,A,v)
        J = min(J,label(n,s,L,5,g,effort))
        if E < 10**8:
            J6 = min(J6,label(n,s,L,6,g,effort))
        v = max(v,t.goal-H-sum(A))
        w = max(v,2*v-J,w)
        if w>W or v>C or 2*v>E+J6:
            return None
        g = max(g,t.goal-H-min(C,W,(W+J)//2,(E+J6)//2))
        if g>sum(A):
            return None
        if effort and L and w and 3*L>prices.stock(n,5):
            h = max(h,holes.raw(n,5,L,w,1 if effort==3 else 4)-10)
            if h+L>prices.stock(n,5):
                return None
        if effort and l>r:
            Z = min(J,J6,label(n,s,L,l,g,effort))
            if not price(t,L,H,A,J,h,Z):
                return None
            if effort>=2 or j:
                ng,nv = local(t,L,H,J,Z,g,w,A)
                v = max(v,nv)
                g = max(g,ng)
                if g>sum(A):
                    return None
                w = max(w,v,2*v-J)
                if w>W or v>C or 2*v>E+J6:
                    return None
        if effort>=2 and 8*L>(n+1)**2:
            U,V = marks.profile(n,5,L,6 if effort==2 else 2,min(9,l))
            W = min(W,U)
            if w>W or V<w+2*v:
                return None
            g = max(g,t.goal-H-min(W,(W+J)//2,(V-w)//2,(V+J)//4))
            if g>sum(A):
                return None
        if j and old==(w,h,g,J,A,v):
            break
        if j+1<(1,3,5,8)[effort] and w:
            A = tuple(map(min,A,bands.caps(n,5,s,r,L,w,h)))
    return bands.State(L,H,J,w,W,g,A,h)

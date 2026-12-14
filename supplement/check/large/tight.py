"""Inferences from a strict family on a bounded interval of parameters."""
from functools import lru_cache
from math import comb

from large import profiles as pr, triples, two, centers


@lru_cache(80000)
def native(n,k,d,v):
    D=(n-1)//(k-1)
    return triples.support(triples.increments((n+d-1)//d,D,d),k-1,v*triples.SCALE)


@lru_cache(50000)
def restricted(n,k,d,v,U):
    # Any trial rate 0 <= r <= v gives a valid upper bound.
    def value(r):
        return native(n,k,d,r)+(v-r)*U*triples.SCALE
    lo,hi=0,v
    while lo<hi:
        t=(lo+hi)//2
        if value(t)<=value(t+1):
            hi=t
        else:
            lo=t+1
    return min(value(v),value(lo))


@lru_cache(30000)
def other(n,k,v,U):
    if not U:
        return triples.other(n,k,v)
    assert len(U)==(n-1)//(k-1)-1
    return sum(restricted(n,k,d,v,u) for d,u in enumerate(U,2))


@lru_cache(60000)
def chain_value(n,k,d,u):
    from six import prices
    assert 4<=k<=n<=240 and 1<=d<=n and 0<=u<=1000
    board=120 if n<=120 else 240
    return prices.table(k,d,u,board)[(n-1)//d]


@lru_cache(30000)
def chain(n,k,v,U):
    D=(n-1)//(k-1)
    assert not U or len(U)==D-1
    amount=0
    for d in range(2,D+1):
        upper=U[d-2] if U else pr.stock(1+(n-1)//d,k)
        amount+=min(chain_value(n,k,d,r)+(v-r)*upper
                    for r in (v,3*v//4,v//2,v//4,0))
    return amount


def ceiling_t(z,k,u,v,facts,use_chain):
    """Total support less coverage for rows of size at least k.
    Keep the assignments to pitches separate for the two methods.
    """
    U=facts.get(('upper',k),())
    first=(triples.ordinary(z.n,k,u)+other(z.n,k,v,U))//triples.SCALE
    if use_chain:
        second=chain_value(z.n,k,1,u)+chain(z.n,k,v,U)
        return min(first,second)
    return first


def catalogue(z,key,facts):
    from six import prices
    _,k,u,v,t,w=key
    n,m=z.n,z.m
    assert m<=k<=z.a and 7<=k<=n<=120 and 0<=w<=t and min(u,v)>=0
    debit=prices.extra(((n+9)//10)*10,k,t,w)
    extra=max(0,facts.get(('holes',k),0)-comb(k,2))
    P=z.p-pr.ordinary_max(n,m,k)+pr.stock(n,k)
    G=z.g-pr.through(n,m,k)
    return triples.nonap(n)+ceiling_t(z,k,u,v,facts,True)+debit-u*(P+extra)-v*G


def income(z,key,facts):
    _,k,u,v,C,i,j=key
    assert z.m<=k<=z.a and u>=0 and v>=0 and C>=0
    n,m=z.n,z.m
    amount=ceiling_t(z,k,u,v,facts,key[0]==21)
    if C>100:
        assert i
        debit=two.refund(n,m,i,j,C-101,True)
    else:
        debit=two.refund(n,m,i,j,C) if i else triples.refund(n,m,C)
    credit=max(0,facts.get(('holes',k),0)-comb(k,2))
    P=z.p-pr.ordinary_max(n,m,k)+pr.stock(n,k)
    G=z.g-pr.through(n,m,k)
    return (triples.nonap(n)+amount
            +debit-u*(P+credit)-v*G)


def excluded(z,t,facts):
    """Forbidden positive overlap sizes below t-1, at size t."""
    n=z.n
    assert 4<=t<=30 and 2*t<=n
    allowed=set(range(2,t-1))
    for (kind,k,*rest),demand in facts.items():
        if kind!='charge' or max(t,z.b)+max(t,z.s)+k>n:
            continue
        q,=rest
        p=max(0,z.p-pr.stock(n,z.m)+pr.stock(n,k))
        allowed={i for i in allowed
                 if demand<=pr.overlap(n,k,z.b,z.s,p,q,t,t,i)}
    return allowed


def sparse(z,t,j,facts):
    """Bound the size-t population at deletion cost >= j by the
    permitted overlaps. None means the test gives no bound.
    """
    assert 1<=j<=5
    n=z.n
    allowed=excluded(z,t,facts)
    if t<z.a:
        # All such rows go through a common pair.
        if not allowed:
            if j>=2:
                return 1
            for (kind,k,*rest),w in facts.items():
                if kind!='charge' or max(t,z.s)+max(z.b,t)+k>n:
                    continue
                q,=rest
                p=max(0,z.p-pr.stock(n,z.m)+pr.stock(n,k))
                blocks=pr.chain(z.b,z.s,t-1)+((0,1,1),)
                if pr.lists(n,k,q,p,blocks)<w:
                    return max(t+1,z.s)
        if j>=2 and not any(i<=t-j for i in allowed):
            return 1
    if not allowed:
        return n
    if j<2:
        return None
    top=max([1]+[i for i in allowed if i<=t-j])
    if top==1:
        return n
    h=(2*t-3)**2
    if top==2 and h>n:
        return n*(h-1)//(h-n)
    return None


def force(z,charge,facts,method,level=1,step=4):
    """Record a proved lower bound for W_q on the rows of size >= k.
    Optionally infer additional ordinary coverage or nonunit losses.
    Return None upon contradiction.
    """
    kind,k,q,w=charge
    assert kind==9 and all(type(v) is int for v in charge)
    assert z.m<=k<=z.a and 1<=q<=5 and 1<=w<=q*z.n*z.n
    assert method in range(8) and type(step) is int and step>0
    n=z.n
    facts['charge',k,q]=max(facts.get(('charge',k,q),0),w)
    p=max(0,z.p-pr.ordinary_max(n,z.m,k)+pr.stock(n,k))
    if method&1:
        from large import vacant
        assert q==2 and ((5<=k and n<=200) or (9<=k and n<=240))
        H=max(facts.get(('holes',k),0),vacant.raw(n,min(k,9),p,w,step))
        if p+H>(n+1)**2//4:
            return None
        facts['holes',k]=H
    if method&4:
        from five import marks
        assert q==2 and 5<=k<=9 and n<=200 and 8*p>(n+1)**2
        H=max(facts.get(('holes',k),0),marks.raw(n,k,p,w,step,l=min(z.l,9)))
        if p+H>(n+1)**2//4:
            return None
        facts['holes',k]=H
    if method&2:
        U=tuple(pr.stock((n-1)//d+1,k) for d in range(2,1+(n-1)//(k-1)))
        old=facts.get(('upper',k),U)
        credit=max(0,facts.get(('holes',k),0)-comb(k,2))
        if p+credit>pr.stock(n,k):
            return None
        loss=centers.losses(n,k,z.b,z.s,p,q,w,level,credit)
        U=tuple(min(prev,x-y) for prev,x,y in zip(old,U,loss))
        facts['upper',k]=U
        cap=pr.through(n,z.m,k)+sum(U)
        z=z._replace(G=min(z.G,cap)).trimmed()
    return z

@lru_cache(100000)
def distinguished(n,k,b,s,p,q,t,z):
    """If the intersection of two t-sets comprises several classes
    of the prefix through b, the first maximal class has i < z sites.
    """
    def plan(i):
        first = s if i == 1 else b
        row = tuple((j,1,first if j<i else b-i) for j in range(z))
        return pr.lists(n,k,q,p,row+((z,t-z,t-z),))
    return max(plan(i) for i in range(1,z))


def classes(z,t,j,facts):
    """Small-level bound using the classes of the entire short prefix."""
    n = z.n
    assert 6<=t<=min(30,z.b) and 1<=j<=5
    allowed = set(range(2,t+1-j))
    for (kind,k,*rest),w in facts.items():
        if kind!='charge' or t+z.s+k>n:
            continue
        q, = rest
        p = max(0,z.p-pr.ordinary_max(n,z.m,k)+pr.stock(n,k))
        allowed = {i for i in allowed if
                   w <= distinguished(n,k,z.b,z.s,p,q,t,i) and
                   w <= pr.overlap(n,k,z.b,z.s,p,q,t,t,i)}
    if not allowed:
        return z.s+(t-1)*(z.b-1)
    if max(allowed)>2:
        return None
    d,u = (n-2)//(t-2),z.s
    return max((u-1)*(u*(u-1)+(t-1)*(t-2))//(u-2),(u+1)*d,2*(t-1)**2+d)

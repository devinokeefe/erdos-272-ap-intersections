"""Support bounds at a common site of an initial segment."""
from functools import lru_cache

from large.runtime import worker
from large import profiles as pr


@lru_cache(60000)
def joint(n,m,l,p,h,g,G,V,Q,q,u,v,weighted):
    from six.holes import gamma
    proc=worker("sites")
    order=correction=0
    if weighted==2:
        assert 5<=m and n<=200
        k=min(9,m)
        order=k-3
        correction=gamma(n,k)
    elif m>=6 and n<=200:
        if m>=8:
            k=min(m,9)
            order=k-3
            correction=gamma(n,k)
        else:
            order=m-2
            correction=gamma(n,m)
            if m==7:
                correction+=sum((n-1)//t for t in (5,8,12))
    print(n,m,l,p,h,g,G,V,Q,q,u,v,int(weighted),order,correction,
          file=proc.stdin,flush=True)
    return int(proc.stdout.readline())


@lru_cache(60000)
def omitted(n,M,b,k,q):
    return sum(pr.single(n,k,q,i,1,b-1) for i in range(1,M))


def bound(z,key):
    """Charge rows either at the common site or at their first
    contact with a minimum witness away from that site.
    """
    _,q,u,v=key
    n,m,M,a,b,l,s,p,h,g,G=z
    assert n<=249 and b<l and 1<=q<=5 and 0<=u<=20 and 0<=v<=20
    assert M+b+l<=n
    # h is common through b and the unique such point there.
    weighted={17:0,18:1,24:2}[key[0]]
    factor=4 if weighted==1 else 1
    if weighted==2:
        assert q==2 and m>=5 and n<=200
    head=pr.vertex(n,m,s,2 if weighted==2 else 1)
    # Use a minimum row, or a minimum row and another short witness
    # with the same common site.
    alternative=max(sum(pr.single(n,l,q,i,1,b-1) for i in range(1,t))
                    +pr.single(n,l,q,t,M-t,b-t)
                    for t in range(1,min(M,b-1)))
    tail=factor*min(omitted(n,M,b,l,q),alternative)
    def support(Q):
        multiplier=1 if weighted==2 else q
        return joint(n,m,l,p,h,g,G,head,Q,multiplier,u,v,weighted)-p*u-g*v
    def meeting(upper):
        return factor*max(sum(pr.single(n,l,q,j,1,b-1) for j in range(1,t+1))
                          +pr.single(n,l,q,t+1,upper-1-t,upper-1-t)
                          for t in range(1,upper-1))
    if b==4:
        separate=support(s)+tail
        return max(separate,support(n*n)+min(tail,meeting(4)))
    if m==4 and a>=5:
        return max(support(1)+tail,support(n-2)+min(tail,meeting(4)))
    count=n-2 if a>=5 else n*n
    return support(count)+tail

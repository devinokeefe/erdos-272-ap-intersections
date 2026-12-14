"""Stock losses forced by a lower bound on deletion mass."""
from functools import lru_cache

from large.runtime import worker
from large import profiles as pr
from common import grids, blocks


@lru_cache(1000)
def table(n,k,b,s,p,q):
    N=pr.ambient(n)
    zmax=min(k,18,n-s-k)
    dmax=(n-1)//(k-1)
    assert 1<=q<=5 and 4<=k<=b<=s and b+k<=n and zmax>=1
    assert 0<=p<=pr.stock(n,k)
    table=[zmax,dmax]
    raw=0
    for z in range(1,zmax+1):
        raw+=pr.single(n,k,q,z-1,1,s)
        direct=pr.single(n,k,q,0,z,b)
        top,h=pr.charge(n,k,q,0,z,b)
        width=h+blocks.surplus(N,q)[1] if k>=5 else 0
        table.extend((raw,direct,top,width))
    S=max(0,k-2-q)
    for v in range(1,dmax+1):
        table.extend((grids.correction(N,v,q,S),grids.support(N,v,q)))
    for d in range(2,dmax+1):
        P=max(0,p-pr.stock(d-1,k))
        for z in range(1,zmax+1):
            table.append(pr.lists(n,k,q,P,pr.chain(b,s,z)))
    return " ".join(map(str,table))


@lru_cache(30000)
def losses(n,k,b,s,p,q,w,level=1,extra=0):
    assert 20<=n<1000 and 1<=w<=q*n*n
    proc=worker("centers")
    assert level in (0,1) and 0<=extra<=pr.stock(n,k)-p
    print(n,k,p,q,w,level,table(n,k,b,s,p,q),extra,file=proc.stdin,flush=True)
    row=tuple(map(int,proc.stdout.readline().split()))
    assert len(row)==(n-1)//(k-1)-1
    assert all(0<=v<=pr.stock((n-1)//d+1,k)for d,v in enumerate(row,2))
    return row

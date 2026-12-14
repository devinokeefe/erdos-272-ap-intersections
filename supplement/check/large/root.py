"""Integer upper bounds at a common site of a prefix."""
from functools import lru_cache

from large.runtime import worker
from large import profiles as pr


@lru_cache(20000)
def bounds(n,m,l,s):
    assert 4<=m<=l<=s<n<=999
    v=s*(n-2)-s*(s-1)//2
    proc=worker("root")
    print(n,m,l,v,file=proc.stdin,flush=True)
    costs=tuple(map(int,proc.stdout.readline().split()))
    assert len(costs)==3 and min(costs)>=0
    return costs

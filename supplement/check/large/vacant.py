"""Vacancy lower bounds in the downset of ordinary intervals."""
from functools import lru_cache

from large.runtime import worker


@lru_cache(50000)
def raw(n,k,p,w,step):
    from six.holes import gamma
    assert 5<=k<=9 and 1<=step<=n<=240
    extra=gamma(n,k)
    if not p or not w:
        return 0
    proc=worker("vacant")
    print(n,k,extra,p,w,step,file=proc.stdin,flush=True)
    return int(proc.stdout.readline())

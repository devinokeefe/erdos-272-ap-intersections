"""Upper bounds on crooked plus nonunit genuine members at an ordinary floor."""
from functools import lru_cache

from large.runtime import worker


@lru_cache(None)
def periods():
    """Cyclic discrepancy constants in the filtering argument."""
    for d,A,B,C,D in [(2,3,1,1,1),(3,7,2,4,4),(6,21,15,19,22)]:
        for start in range(d):
            f, j = [], []
            for i in range(d):
                counts = [0]
                for b in range(start,start+d):
                    keep = all(d % p or (i+b) % p or i % p == 0 for p in (2,3))
                    counts.append(counts[-1]+int(keep))
                f.append(counts[-1])
                j.append(max(d*c-a*counts[-1] for a,c in enumerate(counts)))
            for v,alpha,beta in ((f,A,B),(j,C,D)):
                assert sum(v) <= alpha
                for i in range(d):
                    for r in range(1,d+1):
                        assert d*sum((v+v)[i:i+r]) <= alpha*r+beta,(d,start,v,i,r)


@lru_cache(None)
def cap(n, p, flag=0, g=10**6, low_g=0, stride=1, ray=10**6):
    """Bound the combined population.

    Require all sizes >=4, at least p ordinary members, between low_g
    and g nonunit members, and at most ray crooked members at any site.
    Flag 0 imposes no further condition. Flag 1 bounds crooked quartets
    by n-2. Flag 2 excludes them. Flag 3 requires a common site in the
    quartets, so each other site is in at most n-2 crooked quartets.
    """
    assert all(type(t) is int for t in (n, p, flag, g, low_g, stride, ray))
    assert 28 <= n <= 375 and n < p <= (n+1)**2//4 - 6
    assert 0 <= flag <= 3 and 1 <= stride <= n
    assert 0 <= low_g <= g <= 10**6 and 0 <= ray <= 10**6
    periods()
    proc = worker("pivot")
    print(n, p, flag, g, low_g, stride, ray, file=proc.stdin, flush=True)
    line = proc.stdout.readline()
    result = [int(v) for v in line.split()]
    assert len(result) == 14 and result[0] >= 0
    return result[0]

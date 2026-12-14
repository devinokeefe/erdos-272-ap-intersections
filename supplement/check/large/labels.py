"""The simultaneous one-deletion bounds, including missing ordinary cells.

Here n is the order, m is a lower bound on member size, p is a lower
bound on the number of ordinary intervals, s bounds the size of a row
avoiding each site, k is the lower cutoff on selected row sizes, and
g is a lower bound on the number of nonunit members.
"""
from functools import lru_cache

from large.runtime import worker


def local():
    from four import labels
    return labels


@lru_cache(12000)
def corners(n, m, p, K, first, step, credit=0):
    """Joint distinct labels on pitches first through floor((n-1)/(K-1)).

    K is a *core* size. The fee grid is 0, step, ..., 1500 per thousand.
    """
    assert 4 <= m <= K + 1 <= n <= 150 and K >= 4
    assert 1 <= first <= (n-1)//(K-1) and step in (25, 100)
    assert 1 <= p <= sum(min(j, n+1-j) for j in range(m, n+1))
    assert 0 <= credit <= local().stock(n,m)-p
    proc = worker("corners")
    print(n, m, p, K, first, step, credit, file=proc.stdin, flush=True)
    line = proc.stdout.readline()
    assert line and line.strip().isdecimal()
    val = int(line)
    assert val <= n * ((n-1)//(K-1) + 1-first)
    return val


@lru_cache(90000)
def upper(n, m, p, s, k, g, level):
    """A bound on the selected one-deletion rows of sizes >= k.

    Levels 0 and 1 use separate destination prices. Levels 2 to 4
    price a final interval of destination pitches simultaneously.
    """
    assert 4 <= m <= k <= n and k >= 5 and 1 <= s <= n
    assert 0 <= p <= sum(min(j, n+1-j) for j in range(m, n+1))
    assert g >= 0 and 0 <= level <= 4
    if level < 2:
        return local().upper(n, m, p, s, k, g, level)
    K = k-1
    first = 4 if level == 4 else max(5, K)
    step = 100 if level == 2 else 25
    count = corners(n, m, p, K, first, step)
    count += sum(local().distinct(n, m, p, k, g, d) for d in range(1, first))
    return count + local().excess(n, m, p, s, k, 10) + (n-1)//(2*(K-1))


@lru_cache(90000)
def occupied(n, m, p, s, k, g, first, credit):
    """Charge covered extra cells against the downward closed omissions
    and use them in the good-interval test, keeping the actual p for cuts.
    """
    assert 4<=m<=k<=n<=150 and k>=5 and 0<=g<=local().nonunit(n,m)
    K=k-1
    core=corners(n,m,p,K,first,25,credit)
    f=local()
    for d in range(1,first):
        exterior=f.exterior(n,m,p+credit,K,d,2)
        if d%2==0:
            exterior=min(exterior+2*((n-1)//d),f.exterior(n,m,p+credit,K,d,3))
        core+=min(exterior,f.distinct(n,m,p,k,g,d))
    return core+f.excess(n,m,p,s,k,10)+(n-1)//(2*(K-1))

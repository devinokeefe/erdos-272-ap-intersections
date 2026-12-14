"""Coloring under a disjunction of genuine profile requirements."""
from functools import lru_cache
from .runtime import worker


@lru_cache(120000)
def _send(text):
    process = worker("chart")
    print(text, file=process.stdin, flush=True)
    reply = process.stdout.readline()
    assert reply and reply.strip().isdecimal()
    return int(reply)


def bound(n,m,k,c,z,states,s=0,h=0,tries=1,cap5=0):
    """Upper on one-deletion rows of size >= k.

    The selected genuine members have sizes >= m. All chosen genuine
    and crooked rows below s meet mask h. Use only a pivot c common to
    all real spans and a phase z mod 6 consistent with all genuine
    pitches. The value z=6 omits the phase constraint. At least one
    of the states must hold for the genuine counts (lo,lo+extra,g,
    ceilings). cap5=1 requires no two chosen sixes share five sites.
    """
    assert 5 <= m <= k <= n <= 79 and 2*m <= n
    assert 0 <= c < n and 0 <= z <= 6 and 0 <= s <= n
    assert 0 <= h < 1 << n and 0 <= tries <= 8 and cap5 in (0,1)
    profiles = sorted(set((x.lo,x.lo+x.extra,x.g,*x.ceilings) for x in states))
    assert profiles and len(profiles) < 65536
    data = [n,m,k,c,z,s,tries,int(cap5),h,len(profiles)]
    for a in profiles:
        assert len(a) == 2+(n-1)//(m-1) and all(0 <= v < 65536 for v in a)
        data.extend(a)
    return _send(" ".join(map(str, data)))

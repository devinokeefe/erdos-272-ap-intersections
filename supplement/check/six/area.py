"""Joint one-deletion bound conditional on the genuine counts."""
from functools import lru_cache
from subprocess import check_output

from four import labels
from four.labels import profile, chains, stock
from . import prices


@lru_cache(12000)
def slots(n, m, c, q, residue):
    """Count the cells at a pivot independently by their endpoints."""
    return sum(j >= c for i in range(residue,c+1,q)
               for j in range(i+(m-1)*q,n,q))


def feasible(n, m, ordinary, g, caps):
    """Check that every pivot and phase needing consideration is returned."""
    shortage = sum(caps)-g
    for c in range((n+1)//2):
        if slots(n,m,c,1,0) < ordinary:
            continue
        for z in range(6):
            required = sum(max(0,caps[d-2]-slots(n,m,c,d,z%d)) for d in (2,3))
            if required <= shortage:
                yield c,z


@lru_cache(8000)
def excess(n, m, p, s, k, B, occ):
    """Total excess above distinct labels and outgoing transfers."""
    assert 4 <= m <= k <= n and k >= 5 and s > 0 and 0 <= p <= stock(n, m)
    D = (n-1)//(k-2)
    pitches = range(1, D+1)
    data = {d: profile(n, m, p, s, k-1, d) for d in pitches}

    @lru_cache(None)
    def chain(d, remaining, bounds):
        if not bounds:
            return 0
        cap, _, _, mid, _, _, _ = data[d]
        return max((min(cap, mid+max(0, z-1)) if bounds[0] else 0)+chain(2*d, 2*s-z, bounds[1:])
                   for z in range(min(remaining, bounds[0])+1))

    answer = 0
    for forced, limits, starts in chains(D, B):
        subtotal = 0
        bounds = {}
        for d in pitches:
            cap, low, common, _, C, r, q = data[d]
            bounds[d] = min(C, q+(min(limits[d-1], occ[d-1])-1)*r) if occ[d-1] else 0
            if d not in forced and occ[d-1]:
                subtotal += min(cap, max(low, common+bounds[d]-1))
        for start in starts:
            run = []
            i = start
            while i <= D:
                run.append(bounds[i])
                i *= 2
            subtotal += chain(start, 2*s, tuple(run))
        answer = max(answer, subtotal)
    return answer

def top(n, m, p, g, k, s, A, h=0):
    """Bound selected one-deletion rows, with >=p ordinary, >=g nonunit,
    >=p+h covered ordinary intervals, and ceilings A indexed from pitch two.
    """
    assert 5 <= m <= k <= n <= 79 and 3*m <= n and 0 < s < n
    assert 0 <= p <= p+h <= stock(n,m)
    assert len(A) == (n-1)//(m-1)-1 and 0 <= g <= sum(A)
    assert all(0 <= v <= stock((n-1)//d+1,m) for d,v in enumerate(A,2))
    D = (n-1)//(k-2)
    coarse = D//2 + labels.excess(n,m,p,s,k,6)
    distinct = [labels.distinct(n,m,p,k,g,d) for d in range(1,D+1)]
    data = (n,m,k,p,p+h,g,9999,*A,*distinct)
    result = check_output([prices.executable("area")],
                          input=" ".join(map(str,data)), text=True)
    best = 0
    needed = set(feasible(n,m,p+h,g,A))
    for line in result.splitlines():
        c,z,a,*sources = map(int,line.split())
        assert len(sources) == D and 0 <= 2*c < n and 0 <= z < 6
        needed.remove((c,z))
        assert 0 <= a <= D*n and all(0 <= x <= d for d,x in enumerate(sources,1))
        if a + coarse <= best:
            continue
        b = D//2 + excess(n,m,p,s,k,10,tuple(sources))
        best = max(best, a + min(b,coarse))
    assert not needed
    return best

def refine(case, states, *, effort=2, rounds=9, split=True):
    """Apply a single bound to several surviving bins whenever possible.

    On splitting, pass on only the inequalities already proved. Stopping
    early on any bin leaves it in the output for further tests.
    """
    from dataclasses import replace
    from .bands import remaining

    n, k, s = case.n, case.k, case.s
    calls = 0
    residual = []

    def batch(group, depth):
        nonlocal calls
        if not group:
            return
        if depth >= rounds:
            residual.extend(group)
            return
        low = min(x.lo for x in group)
        caps = tuple(map(max, zip(*(x.ceilings for x in group))))
        g = min(x.g for x in group)
        h = min(x.lo+x.extra for x in group)-low
        bound = top(n,k,low,g,k,s,caps,h)
        calls += 1
        rest = []
        for x in group:
            if bound < x.J:
                y = remaining(case,x.lo,x.hi,effort,replace(x,J=bound))
                if y:
                    rest.append(y)
            elif len(group) > 1:
                rest.append(x)
            elif x.lo < x.hi and split:
                for p in range(x.lo,x.hi+1):
                    y = remaining(case,p,p,effort,x)
                    if y:
                        rest.append(y)
            else:
                residual.append(x)
        if len(rest) > 1 and 3*len(rest) > len(group):
            j = len(rest)//2
            batch(rest[:j], depth+1)
            batch(rest[j:], depth+1)
        else:
            batch(rest, depth+1)

    batch(states, 0)
    return residual, calls

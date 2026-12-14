"""Generate the finite inequalities, 15 to 239. Only integer arithmetic.

Each row sent to the compiled routine is a list of (minimum number of
missing triples, maximum number of crooked omitters, minimum omitter size).
No proposed upper bound is read from disk.
"""
from math import comb
from pathlib import Path
import sys

from thresholds import threshold

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from common import grids, launch
from large.triples import sieve, refund, target
from infinite.rates import run

if not __debug__:
    raise RuntimeError("Run with assertions")


def check_constants():
    for n in range(15,240):
        N = n-1
        assert all(grids.support(n,g,1,mode="prime") <= N//4 for g in range(1,n))
        if n<32:
            assert 3*threshold(n) >= 2*n
    for j in range(10,240):
        b = target(j-1)
        assert comb(j,3) >= b >= sieve(j-1) > 0
        for k in range(3,j-1):
            simple = comb(j,3) - ((j-1)**2//4)*run(k)//(k-2)
            assert max(simple,(j-k)*sieve(k)) >= b


def bounds(n,s):
    N = n-1
    total = comb(N,2)
    budget = comb(N,3)-N*N//4+N
    slopes = (1,*range(2,2*s+1,max(1,s//5)),3*s)
    sizes = range(s,n)
    ceilings = {0,target(N-1),*(target(s-1)*(5+i)//5 for i in range(8))}
    # Uniform lower bound, indexed by exact size j.
    lower = {j:min(sieve(h-1) for h in range(j,n)) for j in sizes}
    rows = []
    ymax = 3*N
    for z in sorted(ceilings):
        prices = {j:max(lower[j],min(target(j-1),z)) for j in sizes}
        bank = budget+refund(n,s,z)
        ymax = min(ymax, bank//min(prices.values()))
        for slope in slopes:
            rows.append((bank,slope,min(prices[j]-slope*j for j in sizes)))

    # An edge of high degree sum bounds y in terms of absent triples.
    for y in range(ymax+1):
        size = min([y*N]+[(bank-intercept*y)//slope
                          for bank,slope,intercept in rows])
        first = min(max(total-comb(N-b,2)-b,
                        ((N-b)*y-size+b*(N-2)-3+1)//2)
                    for b in range(N+1)) if y>1 else 0
        yield max(first,(N*(y-N)+3)//4,0),y


def bins(n):
    N = n-1
    s = threshold(n)
    assert 10 <= s <= N
    possible = sorted(bounds(n,s))
    cells = comb(N,2)
    width = max(1,n*n//950)
    j = 0
    y = -1
    out = []
    for lo in range(0,cells+1,width):
        hi = min(cells,lo+width-1)
        while j < len(possible) and possible[j][0] <= hi:
            y = max(y,possible[j][1])
            j += 1
        assert y >= 0
        outside = max(k for k in range(N+1) if comb(k,2) <= hi)
        t = max(s,N-outside)
        if not out or out[-1][1:] != (y,t):
            out.append((lo,y,t))
    return out


if __name__ == "__main__":
    check_constants()
    print("Common supports and intrinsic prices passed",flush=True)
    with launch.rust(here / "finite.rs") as exe:
        import subprocess
        data = []
        count = 0
        for n in range(32,240):
            b = bins(n)
            count += len(b)
            data.append(" ".join(map(str,[n,len(b),*(x for row in b for x in row)])))
        print("Omitter bins",count,flush=True)
        subprocess.run([exe], input=("\n".join(data)+"\n").encode("ascii"),check=True)

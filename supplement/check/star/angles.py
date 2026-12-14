"""Uniform primitive-label estimates. All ratios and sums are exact."""
from fractions import Fraction as F
from math import gcd

if not __debug__:
    raise RuntimeError("Assertions must be enabled.")

# z threshold, discount, maximum total excess divided by N, in hundredths.
ANGLES = (
    (0, 14, 120), (2, 17, 100), (8, 22, 140), (11, 25, 140),
    (14, 28, 150), (19, 33, 160), (21, 35, 150), (27, 42, 150),
    (34, 50, 140),
)
MID = 288
BIG = 1600


def wheel():
    primes = [p for p in range(2, 1001) if all(p % d for d in range(2, p))]
    # Remaining primes are odd. Integrate from 999 in steps of two.
    assert sum(F(1,p*p) for p in primes) + F(1,2*999) < F(453,1000)
    mu = {1: 1}
    for p in primes[:6]:
        mu.update({p*d: -v for d,v in mu.items()})
    prop = sum(F(v,d*d) for d,v in mu.items())
    tail = F(453,1000) - sum(F(1,p*p) for p in primes[:6])
    assert prop - tail > F(60,100)
    assert 2*sum(F(1,d) for d,v in mu.items() if v>0 and d>1) < F(3,2)
    assert sum(F(v,d*d) for d,v in mu.items() if 30%d==0) == F(64,100)
    assert sum(F(1,d) for d in mu if 30%d==0 and d>1) == F(7,5)


def coprime(n):
    c = [[0]*(n+1)]
    for i in range(1,n+1):
        row = [0]
        curr = 0
        for j in range(1,n+1):
            curr += gcd(i,j)==1
            row.append(c[-1][j]+curr)
        c.append(row)
    return c


def medium(c):
    for k in range(MID,BIG):
        for a in range(k+1):
            b = k-a
            D = c[a][a]//2 + c[b][b]//2 + c[a][b]
            assert 2000*D >= 607*k*k
    for b in range(BIG):
        for r in range(b+1):
            assert 100*(c[r][b]-c[r][r]) <= 61*r*(b-r)+100*b


def beyond():
    for z,v,_ in ANGLES:
        lam = 1-F(v,100)
        for K,lo,hi,e in ((MID,F(607,1000),F(61,100),1),
                          (BIG,F(60,100),F(64,100),3)):
            h = 1-F(z,100)*(1-lam*hi)
            assert h>0
            assert (h+F(2,K))**2/4 + lam*(F(e,K)+F(4,K*K)) <= lam*lo/2


def tiny(c):
    peaks = [[0]*MID for _ in ANGLES]
    tests = 0
    for k in range(3,MID):
        for a in range(k+1):
            b = k-a
            base = (c[a][a]//2 + c[b][b]//2 + c[a][b]
                    - (a>=2) - (b>=2) - (a*b>0))
            for w in range(b+1):
                tests += 1
                f = (a+1)*(b+1-w)
                if w<=2:
                    f -= sum(min(a+1,3-j) for j in range(w,min(b,2)+1))
                d = base if w<2 else base-c[w-1][b]+c[w-1][w-1]+1
                assert d>=0 and f>=0
                assert f-d <= int(a>=2 and (w>0 or b>=2))
                if 2*f<=d:
                    continue
                for i,(z,v,_) in enumerate(ANGLES):
                    if z*k>100*w:
                        break
                    m = 100*f-(100-v)*d
                    if m>peaks[i][k]:
                        peaks[i][k] = m
    print("Small configurations:",tests)
    for (z,v,cost),peak in zip(ANGLES,peaks):
        prev = 0
        total = F()
        for k in range(3,MID):
            if peak[k]>prev:
                total += F(peak[k]-prev,k)
                prev = peak[k]
        assert total<=cost
        print("Pivot threshold",z,"discount",v,"required",total,"allowed",cost)


if __name__=="__main__":
    wheel()
    c = coprime(BIG)
    medium(c)
    beyond()
    tiny(c)

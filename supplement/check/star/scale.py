"""Exact rational certificates for the large shortest-omitter bound.

No iteration over physical orders and no optimization solver. Run angles.py
as well to check the primitive rectangle constants used below.
"""
from fractions import Fraction as F
from math import factorial
from functools import lru_cache
from thresholds import RATIOS
from angles import ANGLES

if not __debug__:
    raise RuntimeError("Assertions must be enabled.")

LOGS = (F(439,100),F(461,100),F(512,100),F(582,100))
HALF = F(1,2)
QUARTER = F(1,4)
ZETA = F(129,200)
PRICES = [(F(z,100),F(v,100),F(c,100)) for z,v,c in ANGLES]
ZERO = F(0)
ONE = F(1)


def clip(x,l,u):
    return min(max(x,l),u)


def area(a,b,t):
    """Area with sum at least t, in a nonnegative rectangle."""
    return (max(ZERO,a+b-t)**2-max(ZERO,a-t)**2-max(ZERO,b-t)**2)/2


def best(B,l,u,t):
    """Maximum area at side sum B and first side in [l,u]."""
    p = clip(B/2,l,min(B,u))
    return area(p,B-p,t)


class Price:
    def __init__(self,n,slo,log):
        assert sum(log**i/factorial(i) for i in range(26))>F(n,3)
        assert sum(F(1,d*d) for d in range(2,101))+F(1,100)<ZETA
        self.N = n-1
        self.e = e = F(1,self.N)
        self.shi = HALF+15*e
        self.log = log
        assert self.shi<1 and self.N*slo>=33
        assert 8*e<=min(t for _,t,_ in PRICES)

    @lru_cache(None)
    def stock(self,sl):
        e = self.e
        return tuple(area(F(1,2*d)+e,F(1,2*d)+e,sl-e/2)+e*e/8
                     for d in range(2,1+int(ONE/(sl-e))))

    @lru_cache(None)
    def geometry(self,xl,xh,zl,zh,sl,opp):
        e = self.e
        b = 1-xl
        xx = clip((1-zl)/2,xl,xh)
        ru = xx*(1-zl-xx)
        def align(d):
            return best(b/d+e,zl/d,zh/d,sl-e/2)+e*e/8
        ordinary = align(1)
        enclosures = best(b,zl,zh,sl)
        nonunit = ZETA*ru + e*((1-zl)*self.log+HALF)
        omission = ZERO
        for d,free in enumerate(self.stock(sl),2):
            if d==2 and not opp:
                free = ZERO
            line = align(d)
            nonunit += max(line,free-ru/(d*d))
            omission += max(line,free)
        return (ru,ordinary,nonunit,omission,enclosures)

    def bounds(self,box,opp):
        (xl,xh),(zl,zh),(sl,sh) = box
        e = self.e
        ru,o,g,om,Q = self.geometry(xl,xh,zl,zh,sl,opp)
        v = sh-sh*sh/2
        reserve = F(1,8)-(1-xl)**2/16-e if opp else ZERO
        E = (1-sh)**2/2 - min(Q,max(ZERO,1-sh-xl)**2/4)-e/2
        carry = 1+2*(1-sl)**2
        angle = om-reserve+e*(carry-xl-QUARTER)+min(
            e*(k+3*t/4) - t*(E-2*reserve)
            for z,t,k in PRICES if z<=zl)
        other = g+o+v+ru + e*(1-zl+F(9,4))+e*e-HALF
        return angle,other


def run(n,sl,log):
    price = Price(n,sl,log)
    active = (False,True)
    width = sorted({z for z,t,k in PRICES}|{ONE})
    pending = [(((ZERO,ONE),(a,b),(sl,price.shi)),active)
               for a,b in zip(width,width[1:])]
    done = 0
    depth = ZERO
    worst = -ONE
    while pending:
        box,live = pending.pop()
        if box[0][0]+box[1][0]>1:
            continue
        keep = []
        for opp in live:
            a,b = price.bounds(box,opp)
            assert all(isinstance(z,F) for z in (a,b)), (a,b)
            val = min(a,b)
            if val<=0:
                worst = max(val,worst)
                done += 1
            else:
                keep.append(opp)
        if keep:
            gap,i = max((u-l,i) for i,(l,u) in enumerate(box))
            if gap<F(1,100000):
                raise ValueError((box,keep,price.bounds(box,keep[0])))
            depth = max(depth,ONE/gap)
            l,u = box[i]
            m = (u+l)/2
            for interval in ((l,m),(m,u)):
                pending.append((box[:i]+(interval,)+box[i+1:],keep))
    print(n,sl,"leaves",done,"max inverse split width",depth,
          "max",worst,flush=True)
    Price.geometry.cache_clear()
    Price.stock.cache_clear()


if __name__=="__main__":
    assert len(RATIOS) == len(LOGS)
    for (n,sl),log in zip(RATIOS,LOGS):
        run(n,sl,log)

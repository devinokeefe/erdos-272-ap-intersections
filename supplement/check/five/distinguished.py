"""All remaining distinguished intersections of two quintuples."""
from dataclasses import replace
from functools import cache
from math import gcd

from six import narrow
from . import chart, middle as md


def prepare(n):
    """Refine both the omitter threshold and ordinary count as needed."""
    out = []

    def visit(t,L,H,parent):
        effort = 2 if H-L < 16 else 1 if H-L < 32 else 0
        y = md.trial(t,L,H,effort,parent)
        if not y:
            return
        if t.s != t.l and H-L < 16:
            m = (t.s+t.l)//2
            visit(replace(t,s=m),L,H,y)
            visit(replace(t,l=m+1),L,H,y)
        elif H-L >= 4:
            m = (L+H)//2
            visit(t,L,m,y)
            visit(t,m+1,H,y)
        elif t.mode == 'plain':
            visit(replace(t,mode='repeated'),L,H,y)
            visit(replace(t,mode='other'),L,H,y)
        else:
            out.append((t,y,2**n))

    stock = md.prices.stock(n,5)
    high = 13 if n <= 60 else 14 if n <= 70 else 15
    for l,s in ((5,5),(6,7),(8,10),(11,high)):
        for L in range(0,stock+1,64):
            visit(md.Task(n,5,l,s,'plain'),L,min(stock,L+63),None)
    return out


def clear():
    for f in (md.positions,md.places,md.later,md.cover,md.limits):
        f.cache_clear()


@cache
def stock(n,c,z):
    """Individual pitch ceilings at a real-span pivot and CRT phase."""
    return tuple(max(sum(j >= c for i in range(a,c+1,d)
                         for j in range(i+4*d,n,d))
                     for a in range(d) if z == 6 or (a-z)%gcd(d,6) == 0)
                 for d in range(1,1+(n-1)//4))


def narrow_at(n,c,z,items):
    H,*A = stock(n,c,z)
    out = []
    for t,x,k in items:
        if x.lo+x.extra > H:
            continue
        x = replace(x,ceilings=tuple(map(min,x.ceilings,A)))
        y = md.trial(t,x.lo,min(x.hi,H-x.extra),2,x,k)
        if y:
            out.append((t,y,k))
    return out


def color(n,c,z,items,k,limit,tries):
    """A bound from the disjunction is valid for every tuple in it."""
    out = []
    calls = 0

    def visit(group,depth):
        nonlocal calls
        if not group:
            return
        if depth >= limit:
            out.extend(group)
            return
        profiles = narrow.simplify((t,x) for t,x,_ in group)
        bound = chart.bound(n,5,k,c,z,profiles,tries=tries+int(z<6 and depth>3))
        calls += 1
        rest = []
        for t,x,j in group:
            if min(x.J,j if k==6 else x.J) <= bound:
                rest.append((t,x,j))
                continue
            if k == 5:
                x = replace(x,J=bound)
            j = min(j,bound)
            y = md.trial(t,x.lo,x.hi,2,x,j)
            if y:
                rest.append((t,y,j))
        if not rest:
            return
        if group == rest and len(profiles) == 1:
            out.extend(rest)
        elif (len(rest) > 1 and depth+1 < limit and
              (group == rest or (depth>=1 and 4*len(group)<=5*len(rest)))):
            rest.sort(key=lambda p:p[1].lo)
            a = len(rest)//2
            visit(rest[:a],depth+1)
            visit(rest[a:],depth+1)
        else:
            visit(rest,depth+1)

    if k == 6:
        out = [(t,x,j) for t,x,j in items if t.mode=='repeated']
        items = [(t,x,j) for t,x,j in items if t.mode=='other']
    visit(items,0)
    return out,calls


def individual(n,items):
    """Split the ordinary count into singletons. Tighten the vacancies."""
    out = []
    for t,x,j in items:
        for p in range(x.lo,x.hi+1):
            y = md.trial(t,p,p,3,x,j)
            if y and 8*p > (n+1)**2:
                C = max(0,t.goal-p-sum(y.ceilings))
                h = md.marks.raw(n,5,p,y.w,2,C,min(9,t.l))-10
                if p+h > md.prices.stock(n,5):
                    continue
                y = md.trial(t,p,p,3,replace(y,extra=max(h,y.extra)),j)
            if y:
                out.append((t,y,j))
    return out


def conclude(n,c,z,items):
    group = narrow_at(n,c,z,items)
    if z == 6:
        schedule = ((6,4),(5,3))
    else:
        schedule = ((6,4),(5,5),(6,5),(5,7),(6,6),(5,6),(5,8))
    total = 0
    for k,limit in schedule:
        if not group:
            break
        group,calls = color(n,c,z,group,k,limit,int(z<6))
        total += calls
        if limit == 7:
            group = individual(n,group)
    return group,total


def check(n, trace=False):
    assert 34 <= n <= 79
    items = prepare(n)
    total = 0
    for c in reversed(range((n+1)//2)):
        if not items:
            break
        left,b = conclude(n,c,6,items)
        total += b
        if left:
            for z in range(6):
                final,b = conclude(n,c,z,left)
                total += b
                assert not final, (n,c,z,final[0])
        if trace:
            print('Distinguished',n,c,len(items),len(left),total,flush=True)
    print('Distinguished',n,len(items),total,flush=True)
    clear()

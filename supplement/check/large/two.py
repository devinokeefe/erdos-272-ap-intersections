"""Simultaneous correction for enhanced prices at defects one and two."""
from functools import lru_cache
from math import comb, gcd
from itertools import combinations


def run_count(A, k):
    """Number of triples with their AP hull contained, outside fixed core."""
    return sum(all(t in A for t in range(x,z+1,gcd(y-x,z-x)))
               for x,y,z in combinations(sorted(A),3))-comb(k,3)


@lru_cache(None)
def single(k,h):
    return sum(gcd(x+h,y+h) >= h for x,y in combinations(range(k),2))


@lru_cache(None)
def fee(k,j):
    if j == 1:
        return comb(k,2)-k//2
    assert j == 2 and 5 <= k <= 13
    exceptional = max(single(k,h) + (2*h >= k) for h in range(2,k))
    return k*k-max(exceptional, k//2+1)


def grids(k,j):
    C=set(range(k))
    for h in range(2,k):
        if j==1:
            yield C|{-h}
            continue
        for r in range(h,2*k-1):
            yield C|{-h,k-1+r}
            if r>h:
                yield C|{-h,-r}
        # One half-integer label, and one aligned.
        A={2*x for x in C|{-h}}
        for y in range(1-2*h,2*(k-1),2):
            yield A|{y}
    if j==1:
        C=set(range(0,2*k,2))
        for y in range(1,2*(k-1),2):
            yield C|{y}
        return
    # Two half-integer labels.
    C=set(range(0,2*k,2))
    for x,y in combinations(range(3-2*k,4*k-4,2),2):
        yield C|{x,y}
    # Two labels at thirds, in a four-term progression.
    C=set(range(0,3*k,3))
    for r in range(1,k):
        if r%3:
            for a in range(k-r):
                yield C|{3*a+r,3*a+2*r}


@lru_cache(None)
def patterns(k,j):
    price=comb(k,2) if j==1 else fee(k,j)
    hits={}
    for A in grids(k,j):
        excess=run_count(A,k)+price-(k*k if j==2 else comb(k,2))
        if excess<=0:
            continue
        left,right=min(A),max(A)
        for mask in (sum(1<<(z-left) for z in A),sum(1<<(right-z) for z in A)):
            hits[mask]=excess
    return tuple((k0,price-v) for k0,v in hits.items())


@lru_cache(100000)
def progress(mask):
    if not mask:
        return False
    if mask.bit_count()<=2:
        return True
    mask //= mask&-mask
    d=(mask-1)&(1-mask)
    return mask*(d-1)+1 == 1 << (mask.bit_length() + d.bit_length()-2)


@lru_cache(1600)
def bands(m,a,b,C,full=False):
    # C=0 omits all defect-one adjustments from this calculation.
    assert 4<=m<=20 and 5<=a<=b<=13 and type(C) is int and 0<=C<=100
    chosen={}
    for j in (1,2):
        for k in (range(m-1,22) if j==1 else range(a,b+1)):
            if j==1 and C==0:
                break
            if j==1 and (comb(k,2)-k//2>=C and
                         all(comb(k,2)-single(k,h)>=C for h in range(2,k))):
                continue
            value=fee(k,j) if j==2 else min(C,comb(k,2) if full else fee(k,1))
            for shape,cost in patterns(k,j):
                if cost<value:
                    chosen[shape]=max(chosen.get(shape,0),value-cost)
    if not chosen:
        return ()
    center=max(mask.bit_length() for mask in chosen)-1
    rows=[]
    for mask,v in chosen.items():
        for i in range(mask.bit_length()):
            rows.append((v,mask.bit_length(),mask<<(center-i)))
    groups=[]
    maxima=[]
    for v,L,row in sorted(rows,reverse=True):
        for group in groups:
            if all(not progress(row&z) for z in group):
                break
        else:
            group=[]
            groups.append(group)
        group.append(row)
    # The contribution of a group for each maximum permitted span.
    for group in groups:
        costs=[0]*(center+2)
        for row in group:
            shape=row//(row&-row)
            i=shape.bit_length()
            costs[i]=max(costs[i],chosen[shape])
        attained=0
        for i,w in enumerate(costs):
            if w>attained:
                maxima.append((i-1,w-attained))
                attained=w
    return tuple(maxima)


@lru_cache(16000)
def refund(n,m,a,b,C=0,full=False):
    return sum((n-1)//span * t for span,t in bands(m,a,b,C,full))

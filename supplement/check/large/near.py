"""Cumulative caps on rows of small positive deletion cost."""
from math import gcd, isqrt
from large.profiles import cache, stock


@cache
def exposure(n,m,p,k):
    count = p-stock(n,m)+stock(n,k)
    if count<=0:
        return n
    lo,hi = k-1,n
    while lo+1<hi:
        mid=(lo+hi)//2
        if stock(mid,k)>=count:
            hi=mid
        else:
            lo=mid
    return n-hi


def cuts(n,p,s):
    """Invert the rectangle bound after removing cuts of width s."""
    value = p-s*(n+1-s)
    if value <= 0 or 2*s >= n+1:
        return n
    return n-2*s-isqrt(4*value-1)


def extreme(n,p,s,r):
    """A far row leaves the first r sites outside the union."""
    width=(n+1-r+isqrt((n+1-r)**2-4*p))//2
    h=cuts(n-r,p,s)
    count=p-s*(width+h)
    return n if count<=0 else n-(isqrt(8*count-1)-1)//2


def many(n,p,s,r,u):
    """Additional bound on labels as opposed to owners."""
    base=cuts(n,p,s)
    if base>=n or u==1:
        return base
    if 8*p <= (n+1+s)**2:
        return n
    M=n+1-r
    if M*M<4*p:
        return base
    if 2*(s+r)>=M or p<=(s+r)*(M-s-r):
        return n
    def value(x):
        return r-x+u*cuts(n-r,p,s+x)+u-1
    return min(n,max(base,value(0),value(r)))


@cache
def extra(d,u):
    """The exceptional edge positions at one fixed label."""
    offsets=set()
    cost=0
    for q in range(2,u+2):
        if d%q==0:
            cost+=int(all(q%i for i in range(2,q)))
            for i in range(-(u+1)*q,(u+2)*q):
                if i%q and sum(h%q!=0 for h in range(min(0,i),max(q,i)+1))<=u:
                    offsets.add(i*(d//q))
    return cost,len(offsets)


def threshold(d,u,r):
    return 2+max((u//(q-1) for q in range(r+1,u+2) if d%q==0),default=0)


@cache
def local(n,m,p,u,d,edge):
    """Per-pitch bounds including X (clique owners), Y (labels),
    per and gamma (per-label multiplicities) and v (sites on a line).
    The edge version discards e exceptions and restores them at the end.
    """
    k=m-u
    T=(n-1)//d+1
    b=min(d,n-(k-1)*d)
    t0=threshold(d,u,1)
    per=(T-t0+1)//(k-t0+1)
    gamma=min(b*per,(n-(t0-1)*d)//(k-t0+1))
    if t0>2 and k>=2*t0-3:
        primes,rep=extra(d,u)
        gamma=min(gamma,(n-d+rep)//(k-1))
        per=min(per,(T-1+rep)//(k-1))
    else:
        assert not edge
    t=2 if edge else t0
    e=primes if edge else 0
    c=(T-t+1)//(k-t+1)
    f=min(c,2+(t-2)//(k-t+1))
    X=Y=n
    exceptional=0
    for j in range(1,u+2):
        if d%j:
            continue
        if j>1:
            exceptional+=T*sum(gcd(a,j)==1 for a in range(1,j))
        t1=threshold(d,u,j)
        L=max(m,t1*d)
        width=exposure(n,m,p,max(L,n-(k-t1)*d))
        X=min(X,width+exceptional)
        Y=min(Y,width+u*exceptional)
        if j==1:
            v=min(T,(width+d-1)//d+1) if width else 0
        s=(t1-1)*d
        P=p-stock(n,m)+stock(n,L)
        if k<2*t1-1 or P<=0 or (edge and P<=stock(2*s,L)):
            continue
        h=cuts(n,P,s)
        r=(k-t1)*d+1
        if P<=stock(n-r,L):
            h=max(h,extreme(n,P,s,r))
        else:
            bound=many(n,P,s,r,u)
            if edge:
                bound=max(bound,cuts(n,P,2*s-d))
            Y=min(Y,bound+u*exceptional)
        X=min(X,h+exceptional)
    X+=e
    Y=min(Y+u*e,u*X)
    return T,b,t,e,c,f,per,gamma,X,Y,v


def at_pitch(n,m,p,u,d,H,edge):
    T,b,t,e,c,f,per,gamma,X,Y,v=local(n,m,p,u,d,edge)
    W=min(T,H-1)
    z=min(X,e+min(H,min(W,v)+u))
    V=min(v,2*W-t)
    Z=min(X,e+V)
    B=max(z,Z)

    def small(a,l,r=0):
        # F(a,l,r) from pair counting with clique size at most a.
        if not l or not a:
            return 0
        g=min(gamma,l*per)
        w=f*a
        F=2*min((u-r)*w,(u-r)*a+(t-1)*g)+u*(g-1)
        K=2*w-1+F
        return min(l*c*a,c*a+F,max(w,(K+isqrt(K*K-4*w*(w-1)))//2))

    def best(*terms):
        return tuple(map(min,zip(*terms)))

    def worst(*terms):
        return tuple(map(max,zip(*terms)))

    def rate(x,y):
        return x*X+y,x*Y+u*y

    def bulk(l):
        # U(l), including the refinement for common edges.
        a=small(B,l)
        base=best(rate(c*l,0),rate(f,a))
        if z>=B or f!=2 or t!=2:
            return base
        b0=small(z,l)
        return best(base,worst(rate(2,b0),rate(1,min(a,3*B+b0)),
                               rate(0,min(a+X,2*(u+1)*B+b0)) if u>=2 else (0,0)))

    same=small(min(z,Z),b-1,1)
    single=tuple(x+y for x,y in zip(bulk(1),rate(0,same)))
    count,weight=best(bulk(b),worst(single,rate(0,small(z,b)),
                                  rate(0,small(Z,b)) if b>=2 and Z>z else (0,0)))
    if c==1:
        def simple(a,l,r):
            return 0 if not l or not a else min(l*a,(2*r+1)*a+u*(l-1))
        aux=max(simple(z-e,b,u),X-e+simple(min(X-e,V),b-1,u-1))
        count=min(count,b*e+aux)
    return min(count,weight),min(weight,u*count)


@cache
def cap(n,m,p,u,H):
    """Assume at least p ordinary members in a family of minimum >= m.
    Count rows of size through H and 1 <= defect <= u and sum their defects.
    """
    assert 2*u+2 <= m <= H <= n and u>=1 and 0<=p<=stock(n,m)
    total=labels=0
    for d in range(1,(n-1)//(m-u-1)+1):
        c,h=at_pitch(n,m,p,u,d,H,False)
        t=threshold(d,u,1)
        if t>2 and m-u>=2*t-3:
            a,b=at_pitch(n,m,p,u,d,H,True)
            c,h=min(c,a),min(h,b)
        total+=c
        labels+=h
    return total,labels

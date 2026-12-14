"""Two exclusive minima. Analytic inequalities and small scalar checks.

Multiplying real lengths by unit makes every breakpoint integral.
The functions below return four times the unscaled area.
"""
from math import lcm, comb, factorial
from fractions import Fraction as Q

if not __debug__:
    raise RuntimeError("Enable assertions")


def area(q, a, b):
    """Four times the integral of max(0,min(t-b,q-t)) from a to q."""
    top=(q-b)**2
    if a<=b:return top
    if a>=q:return 0
    if 2*a>=q+b:return 2*(q-a)**2
    return top-2*(a-b)**2


def large():
    cells=100
    pitches=50
    block=lcm(*range(1,pitches+1))
    unit=block*cells
    scale=unit**2
    peak=(0,)
    for i in range(cells):
        for j in range(cells):
            values=[]
            for pitch in range(1,pitches+1):
                q=unit//pitch
                a=i*block
                b=j*(block//pitch)
                values.append(area(q,a,0)+area(q,0,b)-area(q,a,b))
            # Largest possible first-contact cost and ordinary omitter count.
            u=(i+1)*block
            w=min(unit//2,(j+1)*block) if 2*j<=cells else j*block
            non=sum(values[1:])+scale//pitches
            direct=non+values[0]+4*u*unit-2*u*u
            enclosed=non+scale+2*w*(unit-w)
            score=min(1000*direct+80*scale,1000*enclosed+86*scale)
            peak=max(peak,(score,i,j))
    upper=Q(peak[0],4000*scale)
    assert upper<Q(497,1000)
    print("Normalized boxes",cells**2,"peak",upper,"at",peak[1:])


def stock(L,k):
    if L<k:return 0
    # Direct antidiagonal sum around the peak, subtracting either arm.
    t=L//2
    return (comb(t+1,2)-comb(min(k-1,t)+1,2)
            +comb(L+2-max(t+1,k),2))


def scalar():
    assert sum(Q(1,j*j) for j in range(1,101))+Q(1,100)<Q(329,200)
    assert sum(Q(8**j,1) / factorial(j) for j in range(21))>1250
    assert sum(Q(7**j,1) / factorial(j) for j in range(21))>500
    peak4=(-10**20,)
    peak9=(-10**20,)
    for n in range(58,2500):
        N=n-1
        B=1+comb(n,2)+N//4
        for k in (4,9):
            assert stock(n,k)==sum(min(t,n+1-t) for t in range(k,n+1))
        s4=sum(stock(1+N//d,4) for d in range(1,N//3+1))
        peak4=max(peak4,(s4+5*n+2-B,n))
        if n>=80:
            s9=sum(stock(1+N//d,9) for d in range(1,N//8+1))
            debit=2*comb(n-2,2)+5*N+7*n
            upper=N+84+s9+(debit-2*stock(n,9))//6
            peak9=max(peak9,(upper-B,n))
    assert max(peak4[0],peak9[0])<=0
    print("Excess and order. Empty",peak4,"two minima at least nine",peak9)


if __name__ == "__main__":
    large()
    scalar()
    print("PASS long pairs")

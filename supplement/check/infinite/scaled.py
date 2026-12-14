"""Short-omitter bound from 14,400 onward. All box bounds are rational."""
from fractions import Fraction as Q
from math import factorial, isqrt, prod
from rates import primes, rates

if not __debug__:
    raise RuntimeError("Enable assertions")

A = 120
B = A*A
MESH = 1024


def surplus(t):
    """Five-unit grid correction on the first t primes.
    first stores the index of the least prime already included.
    """
    basis = primes(31)

    def visit(i, first, eta, phi):
        if i == t:
            return max(5*(first+2*eta)-phi, 0) if first < t else 0
        value = visit(i+1, first, eta, phi)
        phi *= basis[i]-1
        while phi < 10*t:
            value += visit(i+1, min(first, i), eta+(i>0), phi)
            phi *= basis[i]
        return value

    return visit(0, t, 0, 1)


def check():
    rates()
    assert sum(Q(10**j, factorial(j)) for j in range(30)) > B
    assert sum(Q(1, j*j) for j in range(2,101))+Q(1,100) < Q(129,200)
    ratios = [Q(surplus(t), max(B, 1+prod(primes(31)[:t]))) for t in range(1, 11)]
    ratios.append(Q(2*110**3, prod(primes(31)[:11])))
    extra = max(ratios)
    nonunit = Q(129,800)+Q(11,B)
    goal = Q(1,2)-Q(5,4*B)
    columns = []
    for j in range(MESH//4+1):
        p = Q(j,MESH)
        high = min(p+Q(1,MESH), Q((B+1)**2,4*B**2))
        a = Q(isqrt(4*j*MESH), MESH)
        triples = min(Q(1,6), Q(1,6)-a*p+a**3/12+Q(2,B))
        columns.append((high, triples))
    peak = (-1,)
    assert 27*A % 20 == 0
    for m in range(27*A//20):
        charge = Q(27,20*A)+Q((m+1)**2,B)
        if m >= 30:
            h = m-5
            close = Q(1,h)+Q(1,2*h-4)+20*(11+Q(5,h))/B+Q(4,h*(h-4))
            rate = Q(9*m*m,50*B)
        for j, (pmax, triples) in enumerate(columns):
            count = charge
            if m >= 30:
                count = min(count, Q(1,B)+triples/rate,
                            Q(1,B)+(4*close+min(charge*(1+extra),triples/rate))/5)
            value = nonunit+pmax+count
            peak = max(peak, (value, m, j))
            assert value < goal, (value, goal, m, j)
    print("Scaled boxes", 27*A//20*len(columns), "correction", extra, "peak", peak)


if __name__ == "__main__":
    check()

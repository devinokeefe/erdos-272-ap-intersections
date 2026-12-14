"""Grid bounds in 'Rows through a progression'. No auxiliary data.

The common AP has k+1 sites at spacing g. U counts the unmarked
sites outside it. General and occupied prices are returned as corrections
to U and to V - union_length respectively. We give the finite maxima,
not a construction of an extremal system. All divisions round down.
"""
from functools import cache, lru_cache
from math import gcd, lcm


@cache
def divisors(g):
    return tuple(x for x in range(1, g+1) if g % x == 0)


@cache
def primes(g):
    return tuple(x for x in divisors(g) if len(divisors(x)) == 2)


@cache
def totient(g):
    return sum(gcd(x, g) == 1 for x in range(1, g+1))


@cache
def ideals(g):
    """All divisor ideals of g containing at least two primes."""
    if len(primes(g)) < 2:
        return ()
    partial = [(1,)]
    for b in divisors(g)[1:]:
        required = set(divisors(b)[:-1])
        partial.extend([D+(b,) for D in partial if required.issubset(D)])
    return tuple(D for D in partial if sum(p in D for p in primes(g)) >= 2)


@cache
def boundary(D):
    return tuple(b for b in divisors(lcm(*D)) if b not in D
                 and all(a in D for a in divisors(b)[:-1]))


@cache
def vertex_cover(vertices, u):
    """Branch on an uncovered edge. An isolated vertex costs nothing."""
    for i, x in enumerate(vertices):
        for j in range(i):
            if gcd(x, vertices[j]) == u:
                return 1 + min(vertex_cover(vertices[:h]+vertices[h+1:], u)
                               for h in (i, j))
    return 0


@cache
def cover(D, u, reserve=0):
    vertices = tuple(r for r in D if r > u and r % u == 0)
    left = tuple(r for r in vertices if not reserve or gcd(r, reserve) != u)
    return len(vertices) - len(left) + vertex_cover(left, u)


@cache
def coefficients(D, reserve=0):
    """Coefficients of the room terms, in order of the layers in D.
    The first vector comes from vertex covers. When unreserved there
    is also one vector per possible distinguished prime.
    """
    graph = tuple(cover(D, u, reserve) for u in D)
    if reserve:
        return (graph,)
    prime = tuple(p for p in D if len(divisors(p)) == 2)
    choices = [tuple(sum(p != pi and u*p in D for p in prime) for u in D)
               for pi in prime]
    return tuple([graph] + choices)


def repeated(n, g, q, D, k=1, reserve=0, mode="both"):
    assert 1 <= k*g < n and q >= 1
    room = tuple(min(2*q, (n-1-k*g)*u//g) for u in D)
    weights = coefficients(D, reserve)
    if mode == "graph":
        weights = weights[:1]
    elif mode == "prime":
        if len(weights) == 1:
            assert D == (1,) and not reserve
            return 0
        weights = weights[1:]
    else:
        assert mode == "both"
    return min(sum(a*b for a, b in zip(room, w)) for w in weights)


@lru_cache(300000)
def base(n, g, q, D, k=1, mode="both"):
    cost = q*len(boundary(D)) - k*sum(totient(b) for b in D[1:])
    return cost + repeated(n, g, q, D, k, mode=mode)


@cache
def reservation_options(D):
    options = []
    for v in D:
        if any(w != v and w % v == 0 for w in D):
            continue
        candidates = [x for x in divisors(lcm(*D))
                      if x % v == 0 and x == lcm(*(d for d in D if x % d == 0))]
        pairs = [(x, y) for x in candidates for y in candidates
                 if x <= y and gcd(x, y) == v]
        assert pairs and (v, v) in pairs
        options.append(tuple(pairs))
    return tuple(options)


@lru_cache(100000)
def reserved(n, g, q, D, k=1):
    @cache
    def cost(x):
        lost = q*sum(x % d != 0 for d in boundary(D))
        credit = k*sum(totient(d) for d in D if x % d != 0)
        return lost - credit + repeated(n, g, q, D, k, x)

    return min(max(min(cost(x), cost(y)) for x, y in choices)
               for choices in reservation_options(D))


@cache
def sites(g, D):
    """Internal offsets forced in a single gap, encoded as bits."""
    return sum(1 << i for i in range(1, g) if g//gcd(g, i) in D)


@lru_cache(100000)
def correction(n, g, q, S=0, banned=0, k=1, mode="both"):
    """Maximum over allowed ideals, relative to U-S. The mask banned
    forbids offsets within one gap, repeated in any of the k gaps.
    Use the unreserved bound at zero reserve for a cheaper calculation.
    """
    assert 1 <= k*g < n and q >= 1 and S >= 0
    best = 0
    for D in ideals(g):
        if banned and sites(g, D) & banned:
            continue
        raw = base(n, g, q, D, k, mode) + S
        if S and raw > best:
            raw = min(raw, reserved(n, g, q, D, k))
        best = max(best, raw)
    return best


@lru_cache(100000)
def support(n, g, q, mode="both"):
    return repeated(n, g, q, divisors(g), mode=mode)


@cache
def rough(g, q):
    if g == 1 or q == 1:
        return 0
    factors = primes(g)
    return sum(max(0, q*(sum(p < primes(b)[0] for p in factors)
                        + 2*sum(p != factors[0] for p in primes(b))) - totient(b))
               for b in divisors(g)[1:])

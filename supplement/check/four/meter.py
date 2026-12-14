"""Integer bounds for one interval of possible ordinary and nonunit counts."""
from functools import cache, lru_cache
from math import comb

from four import contacts, geometry, tariff
from four.contacts import INF, minimum, target, omitted, goal, omitter
from four.labels import stock, nonunit
from large import labels, triples, pivot
from five import marks


def code(case):
    return 0 if case == 'U' else minimum(case)


def coefficients(case):
    if case == 'U':
        return 4, 1
    if minimum(case) == 4:
        return 3, 1
    return 2*minimum(case)-6, minimum(case)-4


@cache
def rates(n, k):
    a, b = tariff.least(k, 1), tariff.least(k, 2)
    c = min(b, triples.target(k-1))
    if c <= a:
        return ((a, b, 0),)
    return (a, b, 0), (c, b, triples.refund(n, k, c))


@lru_cache(80000)
def budget(n, m, p):
    return triples.upper(n, m, p)


def overspent(n, m, s, p, C, Y, J, L):
    """C >= 0 retained crooked, of which >= Y have length >= s.
    J,L bound one-deletion counts in the two groups (total and late).
    """
    total = budget(n, m, p)
    for f, t, c in rates(n, m):
        for l, b, o in rates(n, max(m, s)):
            if f > l:
                continue
            u = min(t-f, b-l)
            need = (f*C + (l-f)*Y + u*max(0, C-J)
                    + (b-l-u)*max(0, Y-L))
            if need > total+c+o:
                return True
    return False


@lru_cache(120000)
def prices(n, m, s, k, p, g, level):
    if k == 4:
        return INF
    best = labels.upper(n, m, p, s, k, g, 1)
    if level and p >= 1 and n-1 >= 4*(k-2) and k <= 8:
        rounded = max(1, (p//5)*5)
        best = min(best, labels.upper(n, m, rounded, s, k, g, 4))
    return best


def charge_limit(n, s, case, p, D, f, o, J, L, E=INF,
                 W=INF, R=INF, threshold=0):
    """Upper on all rows except the retained genuine rows.

    D is the remaining root weight, f,o are lower bounds on ordinary
    counts at and off the root. E concerns rooted quartets in case V.
    W,R are bounds from ordinary coverage on the retained crooked rows.
    If the triple test is used the result need only be valid for totals
    at least threshold. A lower answer rules out this threshold.
    """
    m = minimum(case)
    d, a = coefficients(case)
    L = min(L, J)
    result = -INF
    for Q, r1, r2, x, y, v, u, t, w in contacts.charges(n, s, case, p, f, o):
        X = min(x, u, (u+J)//2, (D+r1)//(d-a), (D+r2+a*J)//d)
        if case == 'V':
            X = min(X, (D+E)//3)
        Y = min(y, t, (t+L)//2)
        cap = min(v, X+Y, (w+J)//2,
                  (2*(D+r2)+d*t+2*a*J+(d-2*a)*L)//(2*d))
        if m >= 5:
            cap = min(cap, Q+W, Q+(W+J)//2, Q+R//(m-2), Q+(R+a*J)//d)
            if (cap >= threshold > Q and
                    overspent(n, m, s, p, threshold-Q, max(0, threshold-X), J, L)):
                cap = threshold-1
        result = max(result, cap)
    return result


def required(n, s, case, p, Z, j, all_j=INF):
    C = max(0, Z-omitted(n, s, case, p))
    if case == 'U':
        N = n-1
        small = min(N*((N-1)//2)//3, s*(N-s)//2 + comb(s, 2)//3) + n-4
        j += small
    return max(C, 2*C-min(j, all_j))


def screen(n, s, case, p, q, g=0, G=INF, level=1):
    """Coarse necessary conditions. Input count ranges [p,q] and
    [g,G]. Return tighter nonunit range, or None for a contradiction.
    """
    m = minimum(case)
    u = omitter(case, s)
    k = 5 if case == 'U' else m
    G = min(nonunit(n, m), G)
    W = R = INF
    for i in range(1 if not level else 6):
        if G < g:
            return None
        limit, D, f, o = geometry.envelope(n, m, s, code(case), p, g)
        G = min(limit, G)
        if G < g:
            return None
        J = prices(n, m, u, k, p, g, level and i > 0)
        L = prices(n, m, u, max(s, m), p, g, 0)
        Z = goal(n, case)-q-G
        bound = charge_limit(n, s, case, p, D, f, o, J, L,
                             W=W, R=R, threshold=Z)
        if bound < Z:
            return None
        low = max(g, goal(n, case)-q-bound)
        if not level:
            return low, G
        if i == 0 and m >= 5 and 8*p > (n+1)**2:
            W, R = marks.profile(n, m, p, max(1, n//12), min(9, max(s, m)))
        need = required(n, s, case, p, Z, J)
        # Small Y uses no nonunit pressure test since r may exceed m.
        if case == 'Y' and n <= 27:
            need = 0
        high = min(G, geometry.stock_limit(n, m, u, p, need)) if need else G
        if low > high:
            return None
        if i and (low, high) == (g, G):
            break
        g, G = low, high
    return g, G


@cache
def ceiling(n, flag, reserve=0):
    """Return a remaining upper bound on ordinary intervals (all sizes)."""
    last = stock(n, 4)
    while last > n and n >= 28:
        for step in (max(4, stock(n, 4)//20), max(3, n//3), 2, 1):
            low = last+1-step
            if low <= n:
                continue
            if last+pivot.cap(n, low, flag, stride=3) < target(n)-reserve:
                last = low-1
                break
        else:
            break
    return last


def cases(n):
    yield 'A', 4
    yield 'B', 4
    end = 9 if n <= 30 else 13 + (n > 60) + (n > 70)
    for s in range(5, end+1):
        for case in ('N', 'U', 'V', 'D'):
            yield case, s
        if n >= 37:
            yield 'F', s
        if n >= 38 and s >= 6:
            yield 'K', s
            yield 'S', s


def grid(n, case, s, width):
    """A disjoint list of remaining boxes (p,q,g,G)."""
    m = minimum(case)
    flag = {'A': 0, 'B': 1, 'L': 0 if s == 4 else 3}.get(case, 3)
    S = stock(n, m)
    if case not in ('Y', 'M'):
        S = min(S, ceiling(n, flag, target(n)-goal(n, case)))

    def visit(p, q, g, G):
        level = (q-p < max(5*width, 30) or 2*p >= S)
        box = screen(n, s, case, p, q, g, G, level)
        if not box:
            return
        g, G = box
        if q-p < width:
            yield p, q, g, G
            return
        t = (p+q)//2
        yield from visit(p, t, g, G)
        yield from visit(t+1, q, g, G)

    return tuple(visit(0, S, 0, nonunit(n, m)))

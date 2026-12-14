"""Contact lists for the minimum-four calculation.

A block (k,e,a,b) uses minimum size k, e excluded sites and two
disjoint lists of sizes a,b.  A pattern contains an allowance Q for
discarded rows, a maximum A among them that may be genuine, the
later blocks (after the first star), and a multiplicity, if used.
"""
from functools import cache, lru_cache
from math import comb, isqrt
from common import grids, blocks
from four import tiny

if not __debug__:
    raise RuntimeError('Enable assertions')

INF = 10**7


def target(n):
    return 2 + comb(n, 2) + (n-1)//4


def goal(n, case):
    """Total required of a counterexample in this test."""
    if case in ('L', 'T', 'TF', 'TN') and n <= 27:
        return target(n)-4
    return target(n)-int(case in ('T', 'L'))


def omitter(case, s):
    """Bound for any site, even when using a smaller local threshold at h."""
    return 9 if case in ('T', 'TN', 'TF') and s == 5 else s


def minimum(case):
    if case in ('A', 'U', 'V', 'L', 'M'):
        return 4
    if case in ('S', 'K'):
        return 6
    return 5


def first_size(case):
    if case in ('F', 'D', 'T', 'Y', 'TF', 'TN', 'DF', 'DN'):
        return 5
    if case in ('S', 'K'):
        return 6
    return 4


def small_prices():
    """Check the extension of the local pair prices through order 79."""
    n = 79
    for g in range(1, n):
        assert grids.support(n, g, 2) <= g-1
        for D in grids.ideals(g):
            if D != (1, 2, 3):
                assert grids.base(n, g, 2, D) <= (3 if g == 12 else 1)
            if 2*g < n:
                assert grids.base(n, g, 2, D, 2) <= 0


def saving(q, p, count):
    if q == 2:
        return isqrt(4*p-1) if p else 0
    if p < count:
        return 0
    return isqrt(4*(p-count+1)-1)-1


@cache
def surcharge(n):
    return max(0, grids.correction(n, 12, 2)-1)


@lru_cache(50000)
def slots(n, q, lists):
    total = 0
    for _, e, a, b in lists:
        assert 0 < a and 0 < b and a+b+e <= n
        total += (n-3+q-e)*a*b - (a*b*(a+b-2))//2
        if q == 2:
            total += min(a*b, 2*a, 2*b) * surcharge(n)
    return total


@lru_cache(50000)
def bill(n, q, lists):
    """Return the sum of separate block prices with its discount data."""
    total = 0
    least = n
    terms = []
    for k, e, a, b in lists:
        k = min(k, n-e-a-b)
        if k < 5:
            return INF, 0, ()
        value, width = blocks.block(n, k, q, e, a, b)
        total += value
        least = min(least, k)
        terms.append((a, b, width))
    return total, least, tuple(terms)


@lru_cache(120000)
def payment(n, q, lists, p):
    total, k, terms = bill(n, q, lists)
    if p and k:
        return total - blocks.saving(n, k, q, p, terms)
    return total


@cache
def quartet_table(n):
    """Upper on the quartet itself plus all its extensions to length five."""
    best = [1]*(sum(min(j, n+1-j) for j in range(6, n+1))+1)
    # The quartet is an AP when there is any extension. Reflect it.
    for d in range(1, (n-1)//3+1):
        for x in range((n-1-3*d)//2+1):
            H = [x+i*d for i in range(4)]
            options = {x-d, x+4*d}
            if d % 2 == 0:
                options.update(t+d//2 for t in H[:3])
            tags = [i for i in options if 0 <= i < n]
            for c in range(x, x+3*d+1):
                one = sum(1 for i in range(c+1) for j in range(max(c, i+5), n)
                          if sum(i <= t <= j for t in H) == 1)
                best[one] = n-3
                # Number of possible intervals with >=2 contacts in [i,j].
                mult = [0]*n
                for i in range(c, -1, -1):
                    k = 0
                    inside = sum(i <= t < c for t in H)
                    extra = sum(i <= t < c for t in tags)
                    for j in range(c, n):
                        inside += j in H
                        extra += j in tags
                        k += (j-i >= 5 and inside >= 2)
                        mult[j] += k
                        if mult[j]:
                            q = n-(j-i+1)+inside+extra-3
                            b = one+mult[j]
                            best[b] = max(best[b], q)
    for i in range(len(best)-2, -1, -1):
        best[i] = max(best[i], best[i+1])
    return best


def quartet_extensions(n, p):
    if n > 51 or not p:
        return n-3
    return quartet_table(n)[p]


def omitted(n, s, case, p):
    if case in ('DF', 'TF'):
        return n-3
    if case in ('DN', 'TN'):
        return n-2
    if n == 27 and case in ('D', 'T'):
        return 14
    if case == 'K':
        return quartet_extensions(n, p)
    return dict(A=0, B=13, N=min(s, (n-1)//3), U=0, V=0,
                F=1, D=n-2, T=n-2, Y=n+1, L=0, M=n-2, S=n+3)[case]


@cache
def patterns(n, s, case):
    """Q=-1 instructs the caller to use the common allowance omitted()."""
    terms = []
    add = terms.append
    if case == 'A':
        for z, t in ((2, 1), (3, 1), (3, 2)):
            stars = tuple((4, i, 1, 4-t*int(i >= t)) for i in range(1, z))
            add((0, 0, stars+((4, z, 4-z, 4-z),), 0))
    elif case == 'B':
        add((13, 13, ((5, 1, 3, 3),), 0))
        add((3, 3, ((5, 1, 1, 4), (5, 2, 2, 2)), 0))
    elif case == 'N':
        q = min(s, (n-1)//3)
        add((q, q, ((s, 1, 3, 3),), 0))
    elif case == 'U':
        add((0, 0, ((s, 1, 1, 3), (s, 2, 2, 2)), 1))
        for j in range(2, n-2):
            add((0, 0, ((s, 1, 1, 3), (s, 2, 1, 3), (s, 3, 1, 1)), j))
    elif case == 'V':
        add((0, 0, ((s, 1, 1, 3), (s, 2, 1, 2), (s, 3, 1, 1)), 0))
        add((0, 0, ((s, 1, 2, 2), (s, 3, 1, 1), (s, 3, 1, 1)), 0))
    elif case == 'L':
        add((0, 0, ((s, 1, 1, 3), (s, 2, 1, 3)), 0))
    elif case == 'M':
        # At 20..27 five labels force four-site omitters to
        # contain the opposite point of the common pair.
        j = 3+int(s == 4 and n >= 28)
        last = max(s, 5) if n <= 27 else s
        add((n-2, 3, ((s, 1, 1, j), (last, 2, 1, 1)), 0))
    elif case == 'Y':
        # The additional case with several triples, proved in Section three.
        assert 5 <= s <= min(17, n-1)
        # At 20..27 r may exceed five. Allow the whole second list.
        j = s if n <= 27 else 4+int(s == 5)
        add((n+1, 9, ((s, 1, 1, j), (s, 2, 1, 1)), 0))
    elif case == 'TF':
        # All quartets contain the prescribed triple.
        add((n-3, 2, ((s, 1, 1, 4), (s, 2, 1, 4)), 0))
    elif case == 'TN':
        # Some quartet misses the third site.
        add((n-2, 6, ((s, 1, 1, 4), (s, 2, 1, 2)), 0))
        if s == 5:
            add((n-2, 6, ((6, 1, 1, 5), (5, 2, 1, 2)), 0))
    elif case == 'DF':
        for q in range(5, n-2):
            last = ((q, 3, 1, 1),)
            add((q, 2, ((5, 1, 1, 4), (5, 2, 1, 4))+last, q))
            add((q, 2, ((5, 1, 1, 5), (5, 2, 1, 3))+last, q))
    elif case == 'T':
        # Three sites meeting every member, ordered as in Lemma lem:witness.
        add((omitted(n, s, case, 0), 6, ((s, 1, 1, 4), (s, 2, 1, 4)), 0))
    elif case in ('D', 'DN'):
        # Remove the common pair.  The remaining graph may be a matching,
        # have incident edges with a third missing the joint, or be a star.
        for j in range(int(s == 5)+1):
            second = ((s+j, 1, 1, 4+j),)
            for q in range(2, (n-2)//2+1):
                add((q, min(6, q), second+((max(s, q), 2, 2, 2),), 0))
            add((omitted(n, s, case, 0), 6, second+((s, 2, 1, 2), (s, 3, 1, 1)), 0))
        if case == 'DN':
            return tuple(terms)
        # At 27 the calling lemma allows at most four quartets
        # on a triple and excludes the contain-or-miss alternative.
        for q in range(2, 5 if n == 27 else n-2):
            last = ((max(s, q), 3, 1, 1),)
            add((q, 2, ((s, 1, 1, 4), (s, 2, 1, 4))+last, q))
            if s == 5:
                add((q, 2, ((5, 1, 1, 5), (5, 2, 1, 3))+last, q))
        if s == 5 and n not in (27, 28, 29, 30, 32):
            q = 4 if n == 31 else 5
            add((q, 2, ((6, 1, 1, 5), (6, 2, 1, 5), (5, 3, 1, 1)), 0))
    else:
        assert case in ('F', 'S', 'K')
        r = first_size(case)
        L = r-int(case == 'S')
        A = dict(F=1, S=16, K=3)[case]
        for z in range(2 if case == 'S' else 1, 4):
            for a in range(z if s == r else 1):
                stars = tuple((s+int(i <= a), i, 1, r-1+int(i <= a))
                              for i in range(1, z))
                if case == 'S' and a == 2:
                    # All rows below six contain a single fixed AP triple.
                    add((n-2, 6, stars+((6, z, 4-z, L-z),), 0))
                else:
                    add((-1, A, stars+((s, z, 4-z, L-z),), 0))
    return tuple(terms)


@lru_cache(30000)
def charges(n, s, case, p, f, o):
    """Joint, early and late charges at clipping one and two.

    The early count includes all removed rows. We may account for these
    rows by an allowance even if no assignment for them was used.
    p, f, o are ordinary floors on retained rows in all, early and late.
    """
    out = []
    m = minimum(case)
    head = ((m, 0, 1, s),)
    for Q, A, tail, j in patterns(n, s, case):
        if Q < 0:
            Q = omitted(n, s, case, p)
        A = min(A, Q)
        together = case in ('S', 'D') and tail[:2] == (
            (s+1, 1, 1, s), (s+1, 2, 1, s))
        values = []
        for q in (1, 2):
            base = slots(n, q, head)
            # At the first star allow genuine short rows, plus one unit
            # per crooked short row unless it has paid two.
            base += A if q == 1 else Q+A
            if case == 'U' and q == 2:
                base += 3*s+j-1
            X = min(base-saving(q, f, s), q*Q+payment(n, q, head, f))
            rest = slots(n, q, tail)
            count = sum(a*b for _, _, a, b in tail)
            Y = min(rest-saving(q, o, count), payment(n, q, tail, o))
            if together:
                # The same omitter misses both tied followers.
                grouped = ((s+1, 1, 2, s),) + tail[2:]
                Y = min(Y, payment(n, q, grouped, o))
            if j >= 3:
                # All the labels at the repeated triple are mandatory
                # in the group missing that triple.
                Y = min(Y, payment(n, q, tail[:-1], 0)+max(q, n-3-j))
            if q == 1 and min(row[0] for row in tail) >= 5:
                Y = min(Y, rest-count)
            both = min(base+rest-saving(q, p, s+count), X+Y,
                       q*Q+payment(n, q, head+tail, p))
            if together:
                both = min(both, q*Q+payment(n, q, head+grouped, p))
            if n <= 25 and case in ('A', 'U'):
                # At most one exceptional slot among these ordered
                # stars and the final rectangle, even across groups.
                exc = int(q == 1 or n == 25)
                X = min(X, base-s+exc-tiny.saving(q, f))
                Y = min(Y, rest-count+exc-tiny.saving(q, o))
                both = min(both, X+Y, base+rest-s-count+exc-tiny.saving(q, p))
            values.extend((X, Y, both))
        # Credits for the removed rows and for potentially shared pairs.
        mean = Q - A
        if case == 'U':
            R = min((n-1)*((n-2)//2)//3, s*(n-1-s)//2 + comb(s, 2)//3)
            offset = (j-1, R+2*(j-1))
        elif case in ('V', 'A', 'L'):
            offset = (0, 0)
        elif case == 'M':
            offset = Q+A, 2*Q+A
        else:
            d, a = 2*m-6, m-4
            offset = ((d-a)*Q-mean, d*Q-mean)
        out.append((Q, *offset, *values))
    return tuple(out)

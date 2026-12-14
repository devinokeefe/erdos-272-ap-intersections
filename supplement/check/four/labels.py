"""One deletion to an AP, arbitrary-precision bounds.

The ambient rows have at least m sites. There are at least p ordinary
rows and g genuine nonunit rows. Every site has an omitter of size at
most s. The selected rows have at least k sites, K = k-1 in a core.
"""
from functools import lru_cache
from itertools import product
from math import gcd, isqrt, lcm

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

cache = lru_cache(50000)


@cache
def stock(n, k):
    return sum(min(j, n+1-j) for j in range(k, n+1))


@cache
def nonunit(n, m):
    return sum(stock((n+d-1)//d, m) for d in range(2, (n-1)//(m-1)+1))


def area(a, b, u):
    """0 <= i < a, 0 <= j < b, i+j <= u."""
    def cone(v):
        return 0 if v < 0 else (v+1)*(v+2)//2
    return cone(u)-cone(u-a)-cone(u-b)+cone(u-a-b)


@cache
def broad(n, m, p, d):
    """Ordinary bound on the distinct labels before adding transfers."""
    q = p-stock(n, m)+stock(n, max(m, 2*d))
    for j in range(1, n+1):
        if (n+1-j)**2//4+d*j < q:
            return j
    return n


@cache
def exterior(n, m, p, K, d, t):
    """Maximum width outside the qualifying ordinary intervals."""
    reach = 1+(K-t)*d
    Q = n-max(m, t*d)
    if reach <= 0 or Q < 0 or not p:
        return n
    answer = 0
    for c in range((n+1)//2):
        x, y = c+1, n-c
        a, b = min(x, reach), min(y, reach)
        need = p-area(x, y, n-m)+area(a, b, Q)
        if need <= 0:
            return n
        while answer < a+b-2:
            e = answer+1
            h = a+b-e
            left = min(a, h//2)
            if area(left, h-left, Q-e) < need:
                break
            answer = e
    return answer


@cache
def cover(n, m, p, K, d):
    h = broad(n, m, p, d)
    a = exterior(n, m, p, K, d, 2)
    if d % 2:
        return min(h, a)
    return min(h, a+2*((n-1)//d), exterior(n, m, p, K, d, 3))


def thresholds(n, a, b, Q, need, w, arm, x=None):
    """Maximal right trims for consecutive left trims, optionally
    requiring a covered midpoint x and forbidding its two spans.
    """
    assert need >= 1
    right = x is not None and x < arm
    left = x is not None and x >= n-arm
    slots = 0
    j = b
    for i in range(a if x is None else min(a, x+1)):
        while slots < need and j:
            j -= 1
            lo = i
            if right and j < n-x-3*w:
                lo = max(lo, x+1)
            elif left and j < n-x:
                lo = max(lo, x-3*w+1)
            slots += max(0, min(a, Q-j+1)-lo)
        if slots < need:
            break
        yield j if x is None else min(j, n-1-x)
        lo = j
        if left and i <= x-3*w:
            lo = max(lo, n-x)
        elif right and i <= x:
            lo = max(lo, n-x-3*w)
        slots -= max(0, min(b, Q-i+1)-lo)


@cache
def midpoint(n, m, p, K, d):
    bound = cover(n, m, p, K, d)
    if d % 2 or bound <= exterior(n, m, p, K, d, 2):
        return bound
    w = d//2
    reach = 1+(K-2)*d
    Q = n-max(m, 2*d)
    arm = (2*K-3)*w
    best = 0
    for c in range((n+1)//2):
        x, y = c+1, n-c
        total = area(x, y, n-m)
        if total < p:
            continue
        a, b = min(x, reach), min(y, reach)
        need = p-total+area(a, b, Q)
        if need <= 0:
            return bound
        args = n, a, b, Q, need, w, arm
        outside = list(thresholds(*args))
        for i, j in enumerate(outside):
            best = max(best, i+j)
        for r in range(w):
            pots = [[] for _ in outside]
            for u in range(w+r, n-w, w):
                for i, j in enumerate(thresholds(*args, u)):
                    pots[i].append(j)
            for i, row in enumerate(pots):
                for count, j in enumerate(sorted(row, reverse=True), 1):
                    best = max(best, i+j+count)
            if best >= bound:
                return bound
    return best


@cache
def grid(n, m, K, d, e, deficit):
    """Loss budget inside one forced genuine residue modulo e."""
    top = (n+e-1)//e
    p = stock(top, m)-deficit
    if p <= 0:
        return top, 0
    lengths = [L for L in {n//e, top} if stock(L, m) >= p]
    sources = [d] if d % 2 else [d//2, d]
    allowance = thin = 0
    gap = False
    for f in sources:
        step, jump = lcm(e, f)//e, lcm(e, f)//f
        k = K//jump
        if k < 2:
            return top, 0
        allowance += max(exterior(L, m, p, k, step, 2) for L in lengths)
        gap |= jump < e
        if jump > 1 or step % 2 == 0:
            thin = lcm(e, min(sources)//gcd(2, min(sources)))
    if gap:
        allowance += 1+max(a for a in range(top)
                           if stock(top-a, max(1, m-a)) >= p)
    return allowance, thin


def allowed(h, e, a, t):
    # Four segments of total length x have at least q forced positions.
    # The exceptions consist of at most a sites plus one class mod t.
    def fits(u):
        x = 2*h-u
        q = max(0, (x-4*(e-1)+e-1)//e)
        if t:
            q -= 4+min((x-4)//t, (q-4)//(t//e))
        return u <= x+a-q
    lo, hi = 0, h+1
    while hi-lo > 1:
        mid = (lo+hi)//2
        if fits(mid):
            lo = mid
        else:
            hi = mid
    return lo


@cache
def modular(n, m, p, K, d, g):
    h = broad(n, m, p, d)
    deficit = nonunit(n, m)-g
    assert deficit >= 0
    best = h
    for e in (2, 3, 5):
        a, t = grid(n, m, K, d, e, deficit)
        if a < (h-1)//e:
            best = min(best, 1+allowed(h-1, e, a, t))
    return best


def distinct(n, m, p, k, g, d):
    """One destination, including the sharper midpoint estimate."""
    return min(midpoint(n, m, p, k-1, d), modular(n, m, p, k-1, d, g))


@cache
def profile(n, m, p, s, K, d):
    """Return independent cap and the costs for simultaneous use."""
    sizes = [(n+d-1-i)//d for i in range(d)]
    slots = [(t-1)//(K-1) for t in sizes]
    T, rho = sizes[0], slots[0]
    pi = T//(K-1)
    assert rho >= 1
    even = d % 2 == 0
    extra = even and any(t >= K and t % (K-1) == 0 for t in sizes)
    total = sum(slots)+extra
    pairs = sum(t//2 for t in slots)+extra
    C = min(total, 2*s, s+pairs)
    h = broad(n, m, p, d)
    cut = min(C*h, 2*h+total)
    cap = cut-max(0, (cut-total+1)//2, (cut+C-1)//C)
    # Internal labels, star, or directed triangle.
    free = h-1
    count = min(free, 2)+max(0, (free-2)//d)
    support = min(h, T, 1+2*count)
    b = 0 if rho == 1 else min(support, 2*max(0, T-K-1))
    groups = sum(T >= (i+1)*(K-1)+3 for i in (1, 2, 3))
    doubles = sum(T >= 2*t+3 for t in (K, 2*K-1))
    inside = min(b+rho if b else 0, 4*groups+max(0, rho-3)+doubles)
    if d == 1:
        steps = 2
        while True:
            length = n-(steps-1)*(K-1)
            if length <= 0 or (length+1)**2//4 < p:
                break
            steps += 1
        cap = min(cap, inside, 4*groups+doubles+min(max(0, rho-3), 2*max(0, steps-3)))
    else:
        penalty = 1+int(rho >= 2)
        cap = min(cap, max(pi+inside, pi+min(b, 2)+C-1, 2*pi+4,
                           3*pi+2*penalty, min(9, 3*pi+3*penalty)))

    width = n+1-isqrt(4*p-1)-1 if p else n
    def packing(j):
        return max(t for t in range(1, pi+1) if t*(K-1)-j < T
                   and ((t-2)*(K-1)-j)*d <= width)
    r = packing(0)
    q = packing(1) if even else r
    C = min(C, q+(d-1)*r)
    mid = sum(even and T >= t for t in (2*K-2, 2*K-1))
    common = max(mid, 2 if rho >= 2 else 0)
    if rho >= 2 and mid and (T+1)//2 >= 2*K-1:
        common = 3
    outside = max(common, q-1)
    groups = sum((i+1)*(K-1)+3 <= T and (i-1)*(K-2)*d <= width for i in (1, 2, 3))
    primary = min(max(rho-3, 0), 2*max(r-3, 0))
    overlap = sum(2*t+3 <= T and (2*t-4)*d+2 <= width for t in (K, 2*K-1))
    internal = primary+overlap+2*groups*(1+int(r >= 3 or T >= 4*K-4))
    low = internal
    if d > 1:
        one = min(q+(r if T >= K+2 else 0), C)
        many = min(rho, 2*min(r, 2, max(T-K-1, 0)))
        low = max(outside+internal, outside+one-1+(2 if T >= 2*K+1 else 0),
                  2*outside+many)
    if d >= 3:
        a = 1+int(rho >= 2)
        low = max(low, 3*outside, 2*outside+a, 2*outside+min(2, q),
                  min(3*outside+2*a, 3+q+outside), min(3*outside+3*a, 6))
    return cap, low, common, mid, C, r, q


@cache
def chains(D, B):
    divs = tuple(range(2, min(B, D//2)+1))
    pitches = range(1, D+1)
    seen = set()
    states = []
    for bits in product((False, True), repeat=len(divs)):
        forced = frozenset(d for h, flag in zip(divs, bits) if flag
                           for d in range(h, D+1, h))
        if forced in seen:
            continue
        seen.add(forced)
        limits = []
        for d in pitches:
            count = min([d]+[1+d//h for h in divs if d % h == 0 and h not in forced])
            limits.append(count)
        starts = tuple(d for d in forced if d % 2 or d//2 not in forced)
        states.append((forced, limits, starts))
    return states


@cache
def excess(n, m, p, s, k, B):
    """Total excess above distinct labels and outgoing transfers."""
    assert 4 <= m <= k <= n and k >= 5 and s > 0 and 0 <= p <= stock(n, m)
    D = (n-1)//(k-2)
    pitches = range(1, D+1)
    data = {d: profile(n, m, p, s, k-1, d) for d in pitches}
    if not B:
        return sum(a[0] for a in data.values())

    @lru_cache(None)
    def chain(d, remaining, bounds):
        if not bounds:
            return 0
        cap, _, _, mid, _, _, _ = data[d]
        return max(min(cap, mid+max(0, z-1))+chain(2*d, 2*s-z, bounds[1:])
                   for z in range(min(remaining, bounds[0])+1))

    answer = 0
    for forced, limits, starts in chains(D, B):
        subtotal = 0
        bounds = {}
        for d in pitches:
            cap, low, common, _, C, r, q = data[d]
            bounds[d] = min(C, q+(limits[d-1]-1)*r)
            if d not in forced:
                subtotal += min(cap, max(low, common+bounds[d]-1))
        for start in starts:
            run = []
            i = start
            while i <= D:
                run.append(bounds[i])
                i *= 2
            subtotal += chain(start, 2*s, tuple(run))
        answer = max(answer, subtotal)
    return answer


@cache
def upper(n, m, p, s, k, g, level):
    """J_k. Level zero uses the midpoint bound and independent excess.
    Level one uses the less expensive exposure and joint excess to 6.
    """
    assert level in (0, 1) and 0 <= g <= nonunit(n, m)
    assert 4 <= m <= k <= n and k >= 5 and s > 0 and 0 <= p <= stock(n, m)
    D = (n-1)//(k-2)
    charge = midpoint if level == 0 else cover
    return (D//2+excess(n, m, p, s, k, 6*level)
            +sum(min(charge(n, m, p, k-1, d), modular(n, m, p, k-1, d, g))
                 for d in range(1, D+1)))

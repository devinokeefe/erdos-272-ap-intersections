"""Finite placement proof. A band is indexed by the actual genuine count t.

Band[t] is an enclosing interval of the nonunit counts still possible
when the total is t. Each placement uses its own bank of graph bounds.
"""
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
import subprocess

from five import marks
from four import geometry
from four.contacts import INF, goal, minimum, omitted, omitter
from four.labels import stock, nonunit
from four.meter import charge_limit, prices, required, code


class Unresolved(Exception):
    pass


def band(boxes):
    out = {}
    for p, q, g, G in boxes:
        for t in range(p+g, q+G+1):
            a, b = out.get(t, (INF, -1))
            out[t] = min(a, max(g, t-q)), max(b, min(G, t-p))
    return out


class Graph:
    """One process; cache keys include all placement parameters."""

    def __init__(self, exe):
        self.proc = subprocess.Popen([str(exe)], text=True, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def close(self):
        self.proc.stdin.close()
        extra = self.proc.stdout.read()
        self.proc.wait()
        self.proc.stdout.close()
        assert self.proc.returncode == 0 and not extra

    @lru_cache(2000)
    def common_triple(self, n, c, z, t, p, g, q):
        """Bound on one-deletion rows with q quartets on an AP triple."""
        assert 2 <= q <= n-3 and p+g <= t and min(p, g) >= 0
        print(n, 5, c, z, 5, 0, t, p, g, 5, 0, 0, 0, 0, q,
              file=self.proc.stdin, flush=True)
        return int(self.proc.stdout.readline())

    @lru_cache(12000)
    def ask(self, n, m, c, z, s, mask, t, p, g, k, mix, limit, quick):
        assert 4 <= m <= k <= n <= 62 and 0 <= c < n and z in range(7)
        assert m <= s <= n and (s == m or 0 < mask < 1 << n)
        assert min(p, g, limit) >= 0 and p+g <= t
        assert mix in (0, 1) and quick in (0, 1)
        if limit:
            assert mix == 1 and k == m
        print(n, m, c, z, s, mask, t, p, g, k, mix, limit, quick,
              file=self.proc.stdin, flush=True)
        ok, size, *pairs = map(int, self.proc.stdout.readline().split())
        if not ok:
            assert limit and not size and not pairs
            return None
        assert ok == 1 and size >= 0 and len(pairs) % 2 == 0
        # Use negative ranks for ascending bisection.
        colors = tuple(-r for r, a in zip(pairs[::2], pairs[1::2]) for _ in range(a))
        assert len(colors) == size
        assert all(x <= y for x, y in zip(colors, colors[1:]))
        return colors


class Placement:
    def __init__(self, graph, n, m, c, z):
        self.graph = graph
        self.args = (n, m, c, z)
        self.bank = defaultdict(dict)

    def price(self, t, p, g, s, mask, k, mix, quick=0, limit=0):
        n, m, c, z = self.args
        if s <= m:
            s, mask = m, 0
        key = (t, p, g, s, mask, quick)
        table = self.bank[k, mix]
        if not limit and key in table:
            return len(table[key])-mix*t
        colors = self.graph.ask(n, m, c, z, s, mask, t, p, g, k, mix, limit, quick)
        if limit:
            return INF if colors is None else len(colors)
        assert colors is not None
        table[key] = colors
        return len(colors)-mix*t

    def saved(self, t, p, g, s, mask, k, late):
        j = ell = INF
        for (i, mix), table in self.bank.items():
            if i > late:
                continue
            for (a, b, d, size, H, _), ranks in table.items():
                if a > t or b > p or d > g:
                    continue
                if H and (size > s or H & mask != mask):
                    continue
                u = bisect_right(ranks, -t)-mix*t
                if i <= k:
                    j = min(j, u)
                ell = min(ell, u)
        return j, ell

    def close(self, case, s, rows, cutoff=None, allowed=None, defer=None):
        n, m, c, z = self.args
        assert minimum(case) == m
        if not rows:
            return
        k = 5 if case == 'U' else m
        late = max(s, k)
        M = goal(n, case)
        u = omitter(case, s)
        tag = code(case)
        whole = (1 << n)-1 if allowed is None else allowed
        assert 0 <= whole < 1 << n
        if not whole:
            return
        pos = [(h, *geometry.inventory(n, m, c, h, s, z)) for h in range(n)]

        def lower(t, p, g, sites, j, ell, exact=False):
            """Necessary lower on the actual total, already >= t."""
            if min(j, ell) < 0:
                return INF
            Z = M-t
            J = min(j, prices(n, m, u, k, p, g, 0))
            L = min(ell, prices(n, m, u, late, p, g, 0))
            W = R = INF
            if m >= 5 and 8*p > (n+1)**2:
                step = 1 if exact and n <= 44 else max(1, n//12)
                W, R = marks.profile(n, m, p, step, min(9, max(m, s)))

            values = [geometry.located(n, m, tag, p, c, h, F, O)
                      for h, F, O, G in sites if F+O >= p and G >= g]
            if not values:
                return INF
            if not exact:
                a, b, d = zip(*values)
                values = [(max(a), min(b), min(d))]
            cap = max(charge_limit(n, s, case, p, D, f, o, J, L, INF, W, R, Z)
                      for D, f, o in set(values))
            if exact and cap >= Z and g and not (case == 'Y' and n <= 27):
                # Test t..t+step-1. At larger totals the required
                # charge can fall by at most two per additional genuine.
                need = required(n, s, case, p, Z, J)
                for step in (8, 1):
                    w = max(0, need-2*(step-1))
                    a, b = (p, w) if step == 1 else (5*(p//5), 5*(w//5))
                    if b and geometry.stock_limit(n, m, u, a, b) < g:
                        return t+step
            return M-cap

        def visit(left, right, g, high, mask, depth):
            # This loop removes a nonempty initial interval each time.
            # Otherwise its recursive calls partition either the sites
            # or the possible nonunit counts into smaller sets.
            while left <= right:
                viable = [(t, a, b) for t in range(left, right+1) if t in rows
                          for a, b in (rows[t],) if a <= high and b >= g]
                if not viable:
                    return
                t = viable[0][0]
                right = viable[-1][0]
                g = max(g, min(a for _, a, _ in viable))
                high = min(high, max(b for _, _, b in viable))
                sites = [(h, F, O, G) for h, F, O, G in pos
                         if mask >> h & 1 and G >= g and F+O+min(high, G) >= t]
                if not sites:
                    return
                mask = sum(1 << h for h, _, _, _ in sites)
                right = min(right, max(F+O+min(high, G) for _, F, O, G in sites))
                high = min(high, max(G for _, _, _, G in sites))
                g = max(g, t-max(F+O for _, F, O, _ in sites))
                p = max(0, t-high)
                if rows[t][0] > high or rows[t][1] < g:
                    left = t+1
                    continue
                j, ell = self.saved(t, p, g, s, mask, k, late)
                step = lower(t, p, g, sites, j, ell)
                if step > t:
                    left = step
                    continue

                # Choice of graph bounds affects efficiency only.
                mixed = int(m <= 5 and case != 'U' and 2*t < stock(n, m)+nonunit(n, m))
                quick = int(high-g > 12 and len(sites) > 8)
                for i, mix in dict.fromkeys(((k, mixed), (k, 1-mixed), (late, 0))):
                    if m == 6 and mix:
                        continue
                    if i > k and ell < INF and mask == whole:
                        continue
                    v = self.price(t, p, g, s, mask, i, mix, quick)
                    if i == k:
                        j = min(j, v)
                    ell = min(ell, v)
                    step = lower(t, p, g, sites, j, ell)
                    if step > t:
                        break
                    if i == k and quick and s > m and not mixed and t-step > n//5:
                        break
                if step <= t:
                    step = lower(t, p, g, sites, j, ell, True)
                if step > t:
                    left = step
                    continue

                if high > g and (s <= m or len(sites) == 1 or
                                  (high-g > max(10, n//2) and (depth < 2 or len(sites) <= 6))):
                    mid = (g+high)//2
                    visit(t, right, g, mid, mask, depth+1)
                    visit(t, right, mid+1, high, mask, depth+1)
                    return
                if s > m and len(sites) > 1:
                    half = sum(1 << entry[0] for entry in sites[:len(sites)//2])
                    visit(t, right, g, high, half, depth+1)
                    visit(t, right, g, high, mask ^ half, depth+1)
                    return
                assert high == g
                if m == 6:
                    j = min(j, self.price(t, p, g, s, mask, k, 1))
                    if lower(t, p, g, sites, j, min(j, ell), True) > t:
                        left = t+1
                        continue
                # One more bound, directly on every retained member.
                if 7*t >= n*n:
                    count = self.price(t, p, g, s, mask, m, 1, limit=25000)
                    if count+omitted(n, s, case, p) < M:
                        return
                if defer is not None:
                    assert case in ('DF', 'TF') and m == k == 5
                    # This count is not settled yet. Find a sufficient
                    # upper on J and require its separate verification.
                    a, b = -1, j
                    while a+1 < b:
                        mid = (a+b)//2
                        if lower(t, p, g, sites, mid, min(mid, ell), True) > t:
                            a = mid
                        else:
                            b = mid
                    if a >= 0:
                        defer((t, p, g, a))
                        left = t+1
                        continue
                raise Unresolved(n, m, c, z, case, s, t, p, g, mask, j, ell)

        top = max(rows)
        if cutoff is not None:
            # The caller has ruled out all actual totals >= cutoff.
            top = min(top, cutoff-1)
        visit(min(rows), top, 0, nonunit(n, m), whole, 0)

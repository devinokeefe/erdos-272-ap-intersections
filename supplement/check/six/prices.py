"""Small common-pair case and the catalogues of low intrinsic counts."""
import atexit
from functools import cache, lru_cache
from math import comb, gcd
from pathlib import Path
import subprocess
from common import launch


@cache
def executable(stem):
    assert stem in ("root", "shapes", "color", "pitch", "area", "located")
    program = launch.rust(Path(__file__).with_name(stem + ".rs"))
    exe = program.__enter__()
    atexit.register(program.__exit__,None,None,None)
    return exe


def stock(n, k):
    return sum(min(i, n + 1 - i) for i in range(k, n + 1))


def target(n):
    return 2 + comb(n, 2) + (n - 1) // 4


def available(n):
    return comb(n, 3) - (n - 1)**2 // 4


@lru_cache(20)
def catalogue(program, n, k, p):
    """All crooked translates in standard position with >= k sites and f < p."""
    problem = "".join(f"{n} {t} {p}\n" for t in range(k, n + 1))
    data = subprocess.check_output([program], input=problem, text=True)
    return [tuple(map(int, line.split())) for line in data.splitlines()]


def color(n, weights):
    """First fit in order of decreasing debit and then increasing physical mask."""
    data = f"{n} {len(weights)}\n" + "".join(f"{v} {bits}\n" for v, bits in weights)
    bill, groups, count = map(int, subprocess.check_output(
        [executable("color")], input=data, text=True).split())
    return bill


@cache
def extra(n, k, p, q):
    """Total debit above f at price p for delta>=2, q for delta=1."""
    assert 6 <= k <= n <= 120 and 0 <= q <= p <= comb(k, 3) and p > 0
    # Embedding in a larger board preserves every shape and its intrinsic count.
    rows = catalogue(executable("shapes"), 79 if n <= 79 else n, k, p)
    bills = [((q if j == 1 else p) - f, bits) for bits, f, j in rows]
    return color(n, [(v, bits) for v, bits in bills if v > 0])


@cache
def worker():
    proc = subprocess.Popen([executable("pitch")], text=True, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)
    launch.register(proc)

    @atexit.register
    def finish():
        # Failure cleanup only. Normal termination is checked synchronously.
        if proc.returncode is None:
            proc.stdin.close()
            proc.stdout.read()
            proc.wait()
            proc.stdout.close()

    return proc


@cache
def table(k, d, u, order=79):
    length = 1 + (order-1) // d
    proc = worker()
    print(length, k, u, d, file=proc.stdin, flush=True)
    result = tuple(map(int, proc.stdout.readline().split()))
    assert len(result) == length and min(result) >= 0
    return result


def activ(n, k, d, u):
    """Upper bound on u times the pitch-d count less its assigned triples."""
    assert 4 <= k <= n <= 120 and 1 <= d <= n and 0 <= u <= 1000
    return table(k, d, u, 79 if n <= 79 else 120)[(n - 1) // d]


@cache
def ord_pr(n, k, low, high, price):
    """Ordinary profit with the count constrained to [low,high]."""
    assert 0 <= low <= high
    return min(activ(n, k, 1, u) + (price - u) * (high if u <= price else low)
               for u in range(1 + max(price, 2 * n)))


@cache
def stock_pr(n, k, price, d, high):
    assert high >= 0
    return min(activ(n, k, d, u) + (price - u) * high for u in range(price + 1))


def ap(bits):
    if not bits:
        return False
    first = bits & -bits
    rest = bits - first
    if not rest:
        return True
    gap = (rest & -rest).bit_length() - first.bit_length()
    return (bits & (bits >> gap)).bit_count() + 1 == bits.bit_count()


def points(bits):
    return tuple(i for i in range(bits.bit_length()) if (bits >> i) & 1)


def debit49(shapes):
    """Normalize the lattice. Pay separately for each possible gcd."""
    normalized = set()
    for bits, f, delta in shapes:
        if delta > 1:
            sites = points(bits)
            assert len(sites) == 7
            d = gcd(*sites)
            normalized.add((21 - f, tuple(x // d for x in sites)))
    assert len(normalized) == 38
    bounds = []
    for d in range(1, 49):
        span = 48 // d
        rows = [(v, sum(1 << x for x in sites)) for v, sites in sorted(normalized, reverse=True)
                if sites[-1] <= span]
        if not rows:
            break
        best = 0
        for v, first in rows:
            groups = []
            bill = v
            for w, bits in rows:
                for a in range(2 + span - bits.bit_length()):
                    row = bits << a
                    if not ap(first & row):
                        continue
                    for group in groups:
                        if all(not ap(row & prev) for prev in group):
                            group.append(row)
                            break
                    else:
                        groups.append([row])
                        bill += w
            best = max(best, bill)
        bounds.append(best)
    return bounds


def short(n):
    def common(g):
        return sum(max(0, min(i - g // d, 2 + (n - 1) // d - i))
                   for d in range(1, g + 1) if g % d == 0 for i in (4, 5, 6))
    return n - 2 + max(map(common, range(1, n)))


def small(program):
    # The upper bounds on activated gains are proved separately in five.
    for n, ceiling in ((37, 2151), (38, 2517)):
        assert 15 * target(n) > available(n) + ceiling
    forms = catalogue(program, 49, 7, 21)
    terms = debit49(forms)
    margins = [21 * (target(n) - short(n)) - available(n) - 5213 - sum(terms)
               for n in range(37, 50)]
    assert min(margins) > 0
    print("Pair through size six, exception costs", terms, "margins", margins)

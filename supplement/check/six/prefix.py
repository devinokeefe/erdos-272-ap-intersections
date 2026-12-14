"""First bounds when the short members have a common pair."""
from . import prices
from large.labels import upper


def allowance(n, k, m):
    """Rows of sizes m,...,k-1 with a common pair."""
    if m == k:
        return 0
    assert 4 <= m < k
    return n - 2 + max(
        sum(max(0, min(i - g//d, 2 + (n-1)//d - i))
            for d in range(1, g+1) if g % d == 0 for i in range(m, k))
        for g in range(1, n))


def verify(n, k, p, q, m, top):
    threshold = prices.target(n) - allowance(n, k, m)
    base = threshold*p - prices.available(n) - prices.extra(top, k, p, q)
    base -= sum(prices.activ(n, k, d, p) for d in range(2, 1+(n-1)//(k-1)))
    limit = prices.stock(n, k)
    least = base
    for low in range(0, limit+1, 10):
        high = min(limit, low+9)
        J = upper(n, k, low, 15, k, 0, 1)
        left = base - J*(p-q) - prices.ord_pr(n, k, low, high, p)
        assert left > 0, (n, k, p, q, low, left)
        least = min(least, left)
    return least


def check():
    for a,b,k,p,q,m in ((50,65,8,32,21,4), (66,79,9,40,28,4),
                       (66,72,8,33,21,8)):
        margins = [verify(n,k,p,q,m,b) for n in range(a,b+1)]
        print("Short prefix", a,b,k,m, "debit", prices.extra(b,k,p,q), "least", min(margins))

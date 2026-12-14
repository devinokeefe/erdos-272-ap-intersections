"""An exact bound using nonnegative integer multiples of valid inequalities."""

from board import first, pitch
from archive import integers


def ordinary(board, phases, rhs, plus, minus):
    """Check an ordinary price inequality. Indices have already been checked."""
    if rhs == 1:
        assert not minus and len(set(plus)) == len(plus)
        if all(i in phases for i in plus):
            return
        assert all(i < board.N for i in plus)
        rows = [i for i in plus if i > 0]
        hulls = [-i for i in plus if i < 0]
        assert len(hulls) <= 1
        board.incompatible(rows)
        assert all(r & h and r & h not in board.legal for h in hulls for r in rows)
        return
    assert rhs == 0 and len(plus) == 1 and plus[0] < board.N
    r = plus[0]
    if len(minus) == 1 and minus[0] < 0:
        assert abs(r) & (-minus[0]) == -minus[0]
    else:
        assert r > 0 and r in board.legal
        step = pitch(r)
        assert len(phases) % step == 0
        assert sorted(minus) == list(phases[first(r) % step :: step])


def bound(board, rec, gains, charges, additional=None, constant=0, special=None):
    """Return numerator and denominator. Directly recompute all residuals.

    The caller may add auxiliary variables and certify extra inequalities.
    No stored objective total enters the bound.
    """
    board.expand(rec, gains)
    d, length = integers(rec, "den", "period")
    N = board.N
    assert d > 0 and 1 <= length < N
    phases = range(N, N + length)
    pay = {r: d * g for r, g in gains.items()}
    pay.update({-h: -d * w for h, w in charges.items()})
    pay.update(dict.fromkeys(phases, 0))
    assert len(pay) == len(gains) + len(charges) + length
    if additional:
        assert min(additional) >= 2 * N
        pay.update({v: d * g for v, g in additional.items()})
    total = d * (sum(charges.values()) + constant)
    for w, b, p, q in rec["rules"]:
        assert type(w) is type(b) is int and w > 0
        assert all(type(i) is int and i in pay for i in p + q)
        if not special or not special(b, p, q):
            ordinary(board, phases, b, p, q)
        total += w * b
        for i in p:
            pay[i] -= w
        for i in q:
            pay[i] += w
    return total + sum(x for x in pay.values() if x > 0), d

"""Prices forcing small rows to avoid any prescribed site at 20 to 22."""

from fractions import Fraction

from archive import blocks, integers
from board import span
from prices import bound


LIGHT = {20: 2447, 21: 2774, 22: 3149}


def check(board):
    n = board.n
    pool = [(r, cost, tuple(board.intrinsic(r))) for r, cost in board.ordinary(15)]
    todo = {(h, v) for h in range((n + 1) // 2) for v in board.X}
    top, count = Fraction(), 0
    for rec in blocks("price", n):
        h, lo, hi = integers(rec, "c", "lo", "hi")
        assert 0 <= h < (n + 1) // 2 and 0 <= lo <= hi < n
        C = 1 << h
        costs = board.weights(lambda t: 5 if t & C else 1)
        gains = {}
        for r, f, triples in pool:
            size = r.bit_count()
            if not span(r, lo, hi) or (not r & C and size < 6):
                continue
            g = 15 - f - 4 * sum(1 for t in triples if t & C)
            if size == 3:
                g -= 10
            if g > 0 or size == 3:
                gains[r] = g
        total, d = bound(board, rec, gains, costs)
        assert total < d * (LIGHT[n] + 1)
        top = max(top, Fraction(total, d * 15))
        count += 1
        for v in range(lo, hi + 1):
            todo.discard((h, v))
    assert not todo
    print("price", n, "blocks", count, "maximum", top, flush=True)

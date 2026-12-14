"""Verify the finite calculations in the two sections on repeated triples
and orders 20 to 27. Run with assertions enabled.
"""

import gc
from tempfile import TemporaryDirectory
from time import monotonic

if not __debug__:
    raise RuntimeError("Assertions must be enabled. Do not use -O.")

from board import Board, rust
import double
import matching
import light
import repeat
import support


def elementary():
    matching.verify()
    repeat.verify()


def order(n, exe):
    board = Board(n, exe)
    with board.edge_check():
        # Bounds involving all rows with few intrinsic triples.
        if n <= 22:
            light.check(board)
        if n <= 23:
            double.check(board, board.marked())
        gc.collect()
        if n >= 21:
            support.check(board)


def main():
    start = monotonic()
    elementary()
    with TemporaryDirectory() as work:
        exe = rust("census", work)
        for n in range(20, 28):
            order(n, exe)
            gc.collect()
            print("verified", n, "elapsed seconds", round(monotonic() - start, 1), flush=True)
    import cover
    cover.run()
    print("total elapsed seconds", round(monotonic() - start, 1))
    print("twenties passed")


if __name__ == "__main__":
    main()

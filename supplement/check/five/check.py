"""Reconstruct the numerical inequalities for the minimum-five argument."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import subprocess

# Local files are loaded as scripts. The parent is the root for shared
# Python modules, independently of the current working directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import launch
from five import distinguished, palette, retained, seven

import patterns
import tariffs
import quintuples


def degrees():
    with launch.rust(Path(__file__).with_name('degree.rs')) as program:
        output = subprocess.check_output([program], text=True)
        expected = ('Degree lists 12588931, bounds [62240, -33007, -252223, -327744, '
                    '-216943, -151931, -229616], pooled 166833\n')
        assert output == expected
        print(output, end='')


def check(orders=range(20,80)):
    if not __debug__:
        raise RuntimeError('Run this checker with assertions enabled.')
    orders = tuple(orders)
    assert orders and all(20 <= n <= 79 for n in orders)
    if any(n <= 36 for n in orders):
        tariffs.check()
    if any(n < 34 for n in orders):
        patterns.check()
        degrees()
        quintuples.check()
    if any(n >= 34 for n in orders):
        palette.check()
    for n in orders:
        if n >= 50:
            seven.check(n)
        if n >= 38:
            retained.check(n)
        if n >= 34:
            distinguished.check(n)
    launch.finish()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('orders', type=int, nargs='*',
                        help='Optional individual orders. Any order below 34 runs the full small-board stage.')
    orders = parser.parse_args().orders or list(range(20,80))
    check(orders)
    if orders == list(range(20,80)):
        print("PASS minimum five")

"""Integer checks for the section on minimum size at least six."""
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise RuntimeError("Checks require Python assertions to be enabled")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import launch
from six import bands, coverage, holes, narrow, prefix, prices, seven


def root_check(program):
    for k, n, bonus in [(6, 200, 1), (7, 200, 0), (8, 200, 0), (9, 240, 0), (7, 200, 1)]:
        tags = holes.TAGS[k]
        if k == 7 and bonus:
            tags = tags + [(-2, 5, 1), (5, 8, 1), (7, 12, 1)]
        data = [n, k, bonus] + [entry for triple in tags for entry in triple]
        subprocess.run([program], input=" ".join(map(str, data)), text=True, check=True)


def basic():
    root_check(prices.executable("root"))
    prices.small(prices.executable("shapes"))
    prefix.check()


def broad():
    for n in range(39,80):
        if n >= 50:
            for case in coverage.short(n):
                assert not bands.sweep(case,64,2,2), case
        tests = list(coverage.tall(n))
        if n >= 50:
            tests.extend(coverage.upper(n))
        area = sum(coverage.test(case) for case in tests)
        print("General bounds",n,"area calls",area,flush=True)


def narrow_range(first, last):
    for n in range(first,last+1):
        narrow.check_order(n)


STAGES = {
    "basic": basic,
    "broad": broad,
    "seven": seven.check,
    "early": lambda: narrow_range(39,45),
    "late": lambda: narrow_range(46,61),
}


def main():
    stages = sys.argv[1:] or STAGES
    for name in stages:
        STAGES[name]()
        print("Six arithmetic complete",name,flush=True)
    launch.finish()
    for name in stages:
        print("Six check passed",name,flush=True)


if __name__ == "__main__":
    main()

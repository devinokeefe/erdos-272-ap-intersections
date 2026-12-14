"""Read the proposed integer multipliers. An end of stream contains no claim."""

import json
import lzma
import struct
import sys
from array import array
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def payload(f, length):
    b = f.read(length)
    assert len(b) == length
    return b


def column(f, code, count):
    a = array(code)
    assert count >= 0 and a.itemsize == struct.calcsize("<" + code)
    a.frombytes(payload(f, a.itemsize * count))
    if sys.byteorder != "little":
        a.byteswap()
    return a


def expand(f, header):
    """A block is JSON followed by optional integer columns.

    The vocabulary holds the signed variable names. For each inequality
    read its two lists of indices, preserving repeats and hence coefficients.
    """
    if "_" in header:
        count, size = header.pop("_")
        assert type(count) is type(size) is int and count >= 0 and size >= 0
        names = column(f, "q", size)
        if header.get("fill") == 2:
            header["dictionary"] = tuple(names)
        w = column(f, "q", count)
        rhs = column(f, "i", count)
        plus = column(f, "I", count)
        minus = column(f, "I", count)
        data = column(f, "H" if size <= 65536 else "I", sum(plus) + sum(minus))
        names = list(map(names.__getitem__, data))
        rules = []
        start = 0
        for a, b, p, q in zip(w, rhs, plus, minus):
            m = start + p
            stop = m + q
            rules.append((a, b, names[start:m], names[m:stop]))
            start = stop
        assert start == len(names)
        header["rules"] = rules
    return header


def reject_real(_):
    raise ValueError("noninteger in witness")


def blocks(tag, n):
    for path in sorted(DATA.glob(f"{tag}{n}-*.xz")):
        with lzma.open(path, "rb") as f:
            while prefix := f.read(4):
                (length,) = struct.unpack("<I", prefix)
                header = json.loads(
                    payload(f, length), parse_float=reject_real, parse_constant=reject_real
                )
                assert type(header) is dict
                yield expand(f, header)
        print("Certificate", path.name, flush=True)


def integers(rec, *names):
    values = tuple(rec[x] for x in names)
    assert all(type(i) is int for i in values)
    return values

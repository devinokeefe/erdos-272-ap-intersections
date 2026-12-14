"""An integer sum of valid inequalities on variables in [0,1].

A list (mass, b, pos, neg) pays a positive multiple of
    sum(x[i] for i in pos) - sum(x[i] for i in neg) <= b.
The calling verifier must establish this inequality for each record.
Repeated indices are coefficients, not distinct variables.
"""
from pathlib import Path
import json
import lzma


def charts(path):
    """One UTF-8 JSON object per line in an XZ stream. No executable data."""
    with lzma.open(Path(path), "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line, parse_float=bad_number, parse_constant=bad_number)
    print("Certificate", Path(path).name, flush=True)


def bad_number(text):
    raise ValueError(f"Only integral data permitted, found {text}")


def upper(record, coefficients, constant, goal):
    """Return the proved upper numerator, requiring strict separation."""
    d = record["den"]
    assert type(d) is int and d > 0
    remainder = {i: d*z for i, z in coefficients.items()}
    total = constant*d
    for mass, b, pos, neg in record["rules"]:
        assert type(mass) is type(b) is int and mass > 0
        total += mass*b
        for i in pos:
            remainder[i] -= mass
        for i in neg:
            remainder[i] += mass
    total += sum(max(0, x) for x in remainder.values())
    assert total < d*goal, (total, d*goal)
    return total

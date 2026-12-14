"""Independently read each compressed file and compare the public inventory.

This is a structural cross-check only. The 13 stages validate the
inequalities, the candidate domains, and the sufficiency of the bounds.
"""
from collections import Counter
from pathlib import Path
from struct import unpack_from
import argparse
import json
import lzma

ROOT = Path(__file__).resolve().parent
CHECK = ROOT / "check"


def require(condition, message="Malformed data"):
    if not condition:
        raise ValueError(message)


def mappings(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Repeated JSON key")
    return result


def reject(value):
    raise ValueError("Nonintegral JSON number " + value)


def decode(raw):
    return json.loads(raw, object_pairs_hook=mappings, parse_float=reject, parse_constant=reject)


def positive(a):
    return type(a) is int and a > 0


def teen(data, name):
    records = terms = 0
    for row in data.splitlines():
        rec = decode(row)
        records += 1
        require(positive(rec["den"]))
        if name.startswith("DUO"):
            rules = rec["static"] + rec["extra"]
        else:
            require(rec["n"] == int(name[-5:-3]))
            rules = rec["rules"]
        require(all(positive(r[0]) for r in rules))
        terms += len(rules)
    return records, terms


def twenties(data, name):
    # Walk the column lengths directly, without constructing the inequalities.
    start = records = terms = 0
    while start < len(data):
        length, = unpack_from("<I", data, start)
        start += 4
        rec = decode(data[start:start+length])
        start += length
        require(positive(rec["den"]))
        records += 1
        if "_" not in rec:
            terms += len(rec.get("rules", []))
            continue
        count, size = rec["_"]
        require(type(count) is type(size) is int and min(count, size) >= 0)
        terms += count
        start += 8*size
        require(min(unpack_from(f"<{count}q", data, start), default=1) > 0)
        start += 12*count
        entries = sum(unpack_from(f"<{2*count}I", data, start))
        start += 8*count + (2 if size <= 65536 else 4)*entries
    require(start == len(data))
    return records, terms


def fifth(data, name):
    # Use offsets. Stop at every low byte and count all indices, without
    # the production decoder's running sum of the indices in a rule.
    i = records = terms = 0

    def integer():
        nonlocal i
        value = shift = 0
        while True:
            digit = data[i]
            i += 1
            value |= (digit & 127) << shift
            if digit < 128:
                return value
            shift += 7

    while i < len(data):
        tag, key, a, b, p, q, u, scale, count = [integer() for _ in range(9)]
        require(a <= b < int(name[-5:-3]) and scale > 0)
        records += 1
        terms += count
        for _ in range(count):
            mass, kind = integer(), integer()
            require(mass > 0 and kind <= 4)
            if kind < 3:
                for _ in range(2):
                    for _ in range(integer()):
                        while data[i] >= 128:
                            i += 1
                        i += 1
            elif kind == 4:
                integer()
    require(i == len(data))
    return records, terms


def large(data, name):
    # Read the public table, independently of PARTS in the arithmetic checker.
    guide = (CHECK / "large" / "README.md").read_text(encoding="utf8")
    lines = [r for r in guide.splitlines() if r.startswith("| " + chr(96) + name + chr(96))]
    require(len(lines) == 1, name)
    _, _, span, sets, total, tests, _ = lines[0].split("|")
    lo, hi = map(int, span.split(" to "))
    next_order = lo
    stats = Counter()
    for a, b, tree in decode(data):
        require(next_order == a <= b <= hi)
        stats["ranges"] += 1
        next_order = b+1
        stack = [tree]
        while stack:
            node = stack.pop()
            require(type(node) is list)
            if not node:
                continue
            tag, *more = node
            if type(tag) is int:
                require(tag in (1,3,5,7,9) and len(more) == 3)
                stack.extend(more[1:])
            elif tag == "n":
                require(len(more) == 2)
                stack.extend(more)
            elif tag in ("p","w","c"):
                require(len(more) == {"p":1, "w":6, "c":5}[tag])
                if tag != "p":
                    stack.append(more[-1])
                stats[tag] += 1
                weights = more[{"p":0, "w":1, "c":3}[tag]]
                require(all(positive(mass) for key, mass in weights))
            else:
                require(tag in ("v","s") and len(more) == (tag == "v"))
                stats[tag] += 1
    conditional = stats["w"] + stats["c"]
    prices = conditional + stats["p"]
    require(next_order == hi+1)
    require((stats["ranges"], prices, stats["v"]) == tuple(map(int,(sets,total,tests))))
    manuscript = (ROOT/"article"/"large.tex").read_text(encoding="utf8")
    row = str(lo) + r"\text{--}" + str(hi) + "&" + "&".join(map(str,(
        stats["ranges"],stats["p"],conditional)))
    require(row + r"\\" in "".join(manuscript.split()), "Large-order table " + name)
    return stats["ranges"], prices


def scan():
    rows = ["path\tbytes\texpanded_bytes\trecords\tterms_or_combinations"]
    readers = {"teen": teen, "twenties": twenties, "five": fifth, "large": large}
    for stage, reader in readers.items():
        counts = Counter()
        for file in sorted((CHECK / stage).rglob("*.xz")):
            raw = file.read_bytes()
            stream = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
            data = stream.decompress(raw)
            require(stream.eof and not stream.unused_data, file.name + " expected one complete stream")
            try:
                records, terms = reader(data, file.name)
                require(records > 0)
            except Exception as error:
                raise ValueError("Review " + file.name) from error
            rel = file.relative_to(ROOT).as_posix()
            rows.append(f"{rel}\t{len(raw)}\t{len(data)}\t{records}\t{terms}")
            counts.update(files=1, compressed=len(raw), records=records, terms=terms)
            del data, stream
        print(stage, dict(counts), flush=True)
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--write-index", action="store_true", help="maintainer mode")
    target = ROOT / "DATA.tsv"
    args = parser.parse_args()
    result = scan()
    if args.write_index:
        target.write_text(result, encoding="ascii", newline="\n")
    else:
        require(target.read_text(encoding="ascii") == result, "Certificate inventory mismatch")
        print("Compressed file inventory verified.")

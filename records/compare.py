"""Compare historical output files without executing a proof or dating a private record."""
import ast
import csv
import hashlib
from collections import Counter
from pathlib import Path
import re

RECORDS = Path(__file__).resolve().parent
V1 = RECORDS.parent / "supplement"
SOURCE_INDEX = "9e54c3baac91b793fc1363496e8060b5745d2c690c1faa82cc407387760bc8e1"
CANDIDATE = "07f46dbe6ca856b067e7af3345ffb81c2ca8b19b2e54d012b1e51e5f93126199"
PUBLISHED = "44d657866f6b616c1632cfa493dc5d2d070c68e558bc3d768572d38423faf4e8"
LEVELS = {37: (6, 7, 8), 38: (6, 7, 8), 39: (6, 7, 8),
          40: (7, 8), 41: (6, 7, 8, 9), 42: (8,)}


def require(ok, context):
    if not ok:
        raise ValueError(context)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_index():
    index = RECORDS / "files.tsv"
    require(digest(index) == SOURCE_INDEX, "Index digest")
    names = set()
    with index.open(encoding="ascii", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = row["path"]
            path = RECORDS / name
            require(name not in names and path.resolve().is_relative_to(RECORDS), name)
            require(path.stat().st_size == int(row["bytes"]) and digest(path) == row["sha256"], name)
            names.add(name)
    expected = {p.relative_to(RECORDS).as_posix() for sub in ["runs", "development"]
                for p in (RECORDS / sub).rglob("*") if p.is_file()}
    require(names == expected and len(names) == 17, "Record inventory")


def manifest(path, expected):
    require(digest(path) == expected, path)
    rows = {}
    for line in path.read_text("ascii").splitlines():
        value, name = line.split("  ", 1)
        require(name not in rows and re.fullmatch("[0-9a-f]{64}", value), line)
        rows[name] = value
    return rows


def compare_inputs():
    old = manifest(RECORDS / "runs/candidate-manifest.sha256", CANDIDATE)
    new = manifest(V1 / "SHA256SUMS", PUBLISHED)
    require((len(old), len(new)) == (299, 302), "Inventory sizes")
    require(set(old) < set(new) and new.keys() - old.keys() ==
            {"article/INDEX.md", "article/LICENSE", "check/LICENSE"}, "New files")
    for name, value in new.items():
        path = V1 / name
        require(path.resolve().is_relative_to(V1) and digest(path) == value, name)
    same = {n for n in old if old[n] == new[n]}
    core = {n for n in old if n.startswith("check/")}
    core.update(["verify.py", "inventory.py", "article/build.py", "PROOF.md", "DATA.tsv"])
    require(same == core and len(same) == 242, "Common files")
    require(sum(n.endswith(".xz") for n in same) == 92, "Compressed inputs")
    print("242 unchanged files including all 92 compressed inputs, 57 changed, 3 added.")
    return [Path(n) for n in same if n.endswith(".xz")]


def placement_log(n, alternate):
    """Read a previous calculation in its original order, discarding only times."""
    suffix = "alternate" if alternate else "primary"
    path = RECORDS / f"development/{n}-{suffix}.txt"
    lines = iter(path.read_text(encoding="utf-8-sig").splitlines())
    last = (n - 1) // 2
    spec = ",".join(map(str, [n, 0, last, 0, 5, *LEVELS[n]]))
    require(next(lines) == f"range {spec} {alternate}", path)
    tiles = []
    for c in range(last, -1, -1):
        for phase in range(6):
            counts = []
            for level in LEVELS[n]:
                *prefix, count, _time = next(lines).split()
                require(prefix == ["level", *map(str, [n, c, phase, level])], path)
                counts.append(int(count))
            *prefix, nodes, calls, open_count, fingerprint, _time = next(lines).split()
            require(prefix == ["tile", *map(str, [n, c, phase])], path)
            require(int(nodes) > 0 and open_count == "0" and counts == sorted(counts)
                    and 0 <= counts[0] and int(calls) == counts[-1]
                    and re.fullmatch("[0-9a-f]{64}", fingerprint), path)
            tiles.append((int(nodes), counts, fingerprint))
    require(next(lines) == f"finish {spec} 0" and next(lines, None) is None, path)
    return tiles


def compare_placements():
    summary = (RECORDS / "development/comparison.txt").read_text("ascii").splitlines()
    placements = calls = 0
    for n in LEVELS:
        tiles = placement_log(n, False)
        require(tiles == placement_log(n, True), f"Placement comparison at {n}")
        size = len(tiles)
        count = sum(counts[-1] for _, counts, _ in tiles)
        require(f"anchor {n} {size} {count} {size} paired joined" in summary, n)
        placements += size
        calls += count
    require((placements, calls) == (720, 202084), "Placement totals")
    print("Six paired development calculations agree on 720 placements and 202084 calls.")


def read_run(name, inputs, terminal, short=False):
    """Check the stage boundaries and count each certificate receipt."""
    lines = (RECORDS / "runs" / name).read_text(encoding="utf-8-sig").splitlines()
    count, identity = (302, PUBLISHED) if short else (299, CANDIDATE)
    stages = {"initial", "common"} if short else set(terminal)
    require(lines[0] == lines[-3] == f"Matched {count} files to SHA256SUMS", name)
    require(lines[1] == f"Input inventory SHA256 {identity}", name)
    end = "Selected checks passed. initial common" if short else "All 13 verification stages passed."
    require(lines[-1] == end and re.fullmatch(r"Elapsed [\d.]+ seconds", lines[-2]), name)
    require(lines.count("Consistency checks passed.") == 1 and
            lines.count("Compressed file inventory verified.") == 1, name)
    plan, = [i for i, line in enumerate(lines) if line.startswith("Plan ")]
    require(sorted(lines[plan].split(" with at most ")[0].split()[1:]) == sorted(stages), name)
    data, active = {}, set()
    for line in lines[plan + 1:-3]:
        if line.startswith("START "):
            key = line[6:]
            require(key in stages and key not in data, line)
            active.add(key)
            data[key] = []
        elif line.startswith("PASS "):
            m = re.fullmatch(r"PASS (\w+) [\d.]+ seconds (\d+) certificate files", line)
            require(m and m[1] in active, line)
            key = m[1]
            active.remove(key)
            rows = data[key]
            require(rows and rows[-1] == terminal[key], key)
            needed = Counter(p.name for p in inputs if p.parts[1] == key)
            require(needed.total() == int(m[2]), key)
            if key == "teen":
                needed["L13.xz"] += 1  # The worked example reads this file again.
            actual = Counter(s[12:] for s in rows if s.startswith("Certificate "))
            require(actual == needed, f"Certificate receipts for {key}")
        else:
            m = re.fullmatch(r"\[(\w+)\] (.*)", line)
            require(m and m[1] in active, line)
            data[m[1]].append(re.sub(r"\belapsed(?: seconds)? \d+(?:\.\d+)?", "elapsed", m[2]))
    require(not active and data.keys() == stages, name)
    return data


def main():
    check_index()
    inputs = compare_inputs()
    compare_placements()
    # Read the v1 completion messages as literals, without importing the verifier.
    tree = ast.parse((V1 / "verify.py").read_text(encoding="utf8"))
    terminal, = [ast.literal_eval(t.value) for t in tree.body if isinstance(t, ast.Assign)
                 and isinstance(t.targets[0], ast.Name) and t.targets[0].id == "TERMINAL"]
    require(len(terminal) == 13, "Stage list")
    windows = read_run("candidate-windows.txt", inputs, terminal)
    linux = read_run("candidate-linux-wsl.txt", inputs, terminal)
    require(windows == linux and sum(map(len, windows.values())) == 990, "Full logs")
    print("All 990 stage output lines agree between the two full candidate runs.")
    short = read_run("v1-short-windows.txt", inputs, terminal, short=True)
    require(all(windows[k] == short[k] for k in short), "Short v1 log")
    print("The two v1 stages agree with the corresponding candidate stages.")
    print("Record comparison only. No mathematical calculations were replayed.")


if __name__ == "__main__":
    main()

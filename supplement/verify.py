"""Run the arithmetic supplement from a clean extraction, with no search software.

Examples (in the directory with SHA256SUMS):
    python -I -B -S verify.py --list
    python -I -B -S verify.py --only initial common
    python -I -B -S verify.py --jobs 4
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Lock
from time import monotonic


ROOT = Path(__file__).resolve().parent
STAGES = {
    "initial": "common point and the first twelve orders",
    "common": "grid ideals, support and private triples",
    "bridge": "finite large-omitter bounds",
    "infinite": "uniform estimates and interval comparisons",
    "star": "one site with only large omitters",
    "pairs": "two-site transversals",
    "teen": "orders 13 to 19 and shared triple bounds",
    "twenties": "repeated triples and orders 20 to 27",
    "three": "links from order 13, triples from order 28",
    "five": "minimum at least five through 36, minimum five through 79",
    "six": "minimum at least six from 37 to 79",
    "four": "minimum four from 28 to 79 and auxiliary tests",
    "large": "minimum at least four from 80 to 999",
}
TERMINAL = {
    "initial": "PASS initial",
    "common": "PASS common",
    "bridge": "PASS finite bridge",
    "infinite": "PASS infinite ranges",
    "star": "PASS unrestricted star",
    "pairs": "PASS transversal pairs",
    "teen": "PASS teen",
    "twenties": "twenties passed",
    "three": "PASS triples",
    "five": "PASS minimum five",
    "six": "Six check passed late",
    "four": "Full minimum-four verification passed, cases 3221",
    "large": "PASS large",
}
# Long jobs first when parallel, otherwise follow the guide.
PRIORITY = ("four", "five", "large", "six", "three", "twenties", "pairs", "teen")
OUTPUT = Lock()


def say(*items):
    with OUTPUT:
        print(*items, flush=True)


def integrity():
    """Detect transfer errors and accidental changes. This is not a signature."""
    found = {}
    for row in (ROOT / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = row.split("  ", 1)
        path = Path(name)
        if (not re.fullmatch("[0-9a-f]{64}", digest)
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                or path.is_absolute() or path.as_posix() != name
                or ".." in path.parts or name in found):
            raise ValueError("Malformed manifest entry " + row)
        source = ROOT / path
        if not source.resolve().is_relative_to(ROOT) or not source.is_file():
            raise ValueError("Missing or misplaced file " + name)
        with source.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("Checksum mismatch for " + name)
        found[name] = digest
    required = {"verify.py", "README.md", "review.py", "PROOF.md", "article/overview.tex",
                "inventory.py", "DATA.tsv",
                "article/main.tex", "article/README.md", "article/build.py",
                *("check/" + stage + "/check.py" for stage in STAGES)}
    for directory in ("article", "check"):
        required.update(p.relative_to(ROOT).as_posix()
                        for p in (ROOT / directory).rglob("*")
                        if p.is_file() and "__pycache__" not in p.parts)
    if set(found) != required:
        raise ValueError(f"Manifest discrepancy {sorted(required ^ set(found))}")
    say("Matched", len(found), "files to SHA256SUMS")
    return found


def run_stage(stage):
    # Each stage has a separate interpreter, working directory and build area.
    # Route even bytecode reads to a fresh directory. Child scripts intentionally
    # see their own source directories, but no user site or PYTHONPATH.
    start = monotonic()
    # Every compressed proof input must reach the end of its reader.
    # The mathematical domain checks in the readers are separate.
    expected = [p.name for p in (ROOT / "check" / stage).rglob("*.xz")]
    if len(expected) != len(set(expected)):
        raise ValueError(f"Repeated certificate filename in {stage}")
    required = Counter(expected)
    if stage == "teen":
        required["L13.xz"] += 1  # separate direct check of the worked example
    consumed = Counter()
    last = None
    say("START", stage)
    exe = ROOT / "check" / stage / "check.py"
    with TemporaryDirectory(prefix="arith-") as folder:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
        env.update(TMPDIR=folder, TEMP=folder, TMP=folder, PYTHONUNBUFFERED="1",
                   PYTHONIOENCODING="utf-8", PYTHONPYCACHEPREFIX=str(Path(folder)/"cache"),
                   PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
        command = [sys.executable, "-B", "-S", str(exe)]
        with subprocess.Popen(command, cwd=folder, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                              errors="replace") as process:
            for line in process.stdout:
                if line.startswith("Certificate "):
                    consumed[line.strip().split(" ", 1)[1]] += 1
                last = line.rstrip("\r\n")
                say("[" + stage + "]", last)
            process.stdout.close()
            status = process.wait()
    elapsed = round(monotonic() - start, 1)
    if status:
        say("FAILED", stage, "exit status", status)
        raise subprocess.CalledProcessError(status, command)
    if last != TERMINAL[stage]:
        raise RuntimeError(f"{stage} missing completion message, last output {last!r}")
    if consumed != required:
        raise RuntimeError(f"{stage} missing {required-consumed}, unexpected {consumed-required}")
    say("PASS", stage, elapsed, "seconds", len(consumed), "certificate files")
    return stage


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="show stages and stop")
    mode.add_argument("--integrity-only", action="store_true", help="only compare files")
    mode.add_argument("--only", choices=STAGES, nargs="+", help="run selected stages only")
    parser.add_argument("--jobs", type=int, default=1, help="concurrent stages (default 1)")
    args = parser.parse_args()
    if not __debug__ or sys.version_info < (3, 11) or sys.maxsize < 2**63 - 1:
        parser.error("Use 64-bit Python 3.11 or later with assertions enabled.")
    if not 1 <= args.jobs <= len(STAGES):
        parser.error(f"--jobs must be between 1 and {len(STAGES)}")
    if args.list:
        for key, name in STAGES.items():
            say(key.ljust(10), name)
        return
    before = integrity()
    identity = hashlib.sha256((ROOT / "SHA256SUMS").read_bytes()).hexdigest()
    say("Input inventory SHA256", identity)
    if args.integrity_only:
        say("Integrity only. No mathematical checks run.")
        return
    for script in ("review.py", "inventory.py"):
        subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / script], check=True)
    selected = args.only or list(STAGES)
    if len(set(selected)) != len(selected):
        parser.error("Repeated stage in --only")
    plan = [s for s in PRIORITY if s in selected] if args.jobs > 1 else []
    plan += [s for s in selected if s not in plan]
    say("Python", sys.version.split()[0], sys.platform)
    if set(plan) - {"initial", "common", "infinite"}:
        say(subprocess.check_output(["rustc", "--version"], text=True).strip())
    say("Plan", *plan, "with at most", args.jobs, "concurrent stages")
    start = monotonic()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        done = list(pool.map(run_stage, plan))
    if (done != plan or set(done) != set(selected) or integrity() != before
            or hashlib.sha256((ROOT / "SHA256SUMS").read_bytes()).hexdigest() != identity):
        raise RuntimeError("Incomplete run or input files changed")
    say("Elapsed", round(monotonic() - start, 1), "seconds")
    if args.only:
        say("Selected checks passed.", *done)
    else:
        if set(done) != set(STAGES):
            raise RuntimeError("Missing stage")
        say("All", len(STAGES), "verification stages passed.")


if __name__ == "__main__":
    main()

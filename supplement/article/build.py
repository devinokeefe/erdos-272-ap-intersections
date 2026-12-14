"""Typeset the paper and its short guide in clean temporary directories."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OUTPUTS = {"main": "Erdos272.pdf", "overview": "Erdos272-overview.pdf"}


def compile_document(job, command, passes):
    with TemporaryDirectory(prefix="article-") as name:
        folder = Path(name)
        # One clean source copy per build. All auxiliary files stay here.
        for item in HERE.rglob("*.tex"):
            dest = folder / item.relative_to(HERE)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(item.read_bytes())
        env = dict(os.environ, SOURCE_DATE_EPOCH="1797206400", FORCE_SOURCE_DATE="1")
        for _ in range(passes):
            result = subprocess.run([*command, job + ".tex"], cwd=folder, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                print(result.stdout.decode("utf8", errors="replace")[-3000:])
                raise RuntimeError("pdfLaTeX failed")
        log = (folder / (job + ".log")).read_text(encoding="utf8", errors="replace")
        problems = ("Overfull", "undefined references", "undefined citations", "multiply defined",
                    "Rerun to get", "Missing character", "Token not allowed", "LaTeX Warning:",
                    "Package hyperref Warning:", "Label(s) may have changed", "destination with the same")
        issues = [s for s in log.splitlines() if any(p in s for p in problems)]
        if issues:
            raise RuntimeError("\n".join(issues))
        match = re.search(r"\((\d+) pages?,\s*[\d,]+ bytes\)", log.replace("\n", " "))
        if not match:
            raise RuntimeError("Page count not found\n" + log[-600:])
        pages = int(match[1])
        if job == "overview" and pages != 2:
            raise RuntimeError(f"Expected two pages for overview, got {pages}")
        return pages, (folder / (job + ".pdf")).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, default=HERE.parent,
                        help="output directory, default the package root")
    parser.add_argument("--repeat", action="store_true", help="compare two fresh builds byte for byte")
    args = parser.parse_args()
    out = args.out.resolve()
    if any(out.is_relative_to(p) for p in [HERE, HERE.parent / "check"]):
        parser.error("Write outside the article and check directories")
    version = subprocess.check_output(["pdflatex", "--version"], text=True, errors="replace")
    print(version.splitlines()[0], flush=True)
    command = ["pdflatex", "-no-shell-escape", "-halt-on-error", "-file-line-error",
               "-interaction=nonstopmode"]
    if "miktex" in version.lower():
        command.append("--disable-installer")
    ready = {}
    for job, filename in OUTPUTS.items():
        pages, data = compile_document(job, command, 3)
        if args.repeat and (pages, data) != compile_document(job, command, 3):
            raise RuntimeError("Builds differ for " + filename)
        ready[filename] = data
        print(filename, pages, "pages, SHA256", hashlib.sha256(data).hexdigest(), flush=True)
        if (out/filename).exists() and (out/filename).read_bytes() != data:
            raise FileExistsError(f"Output differs. Select an empty directory with --out. {filename}")
    out.mkdir(parents=True, exist_ok=True)
    for filename, data in ready.items():
        if not (out / filename).exists():
            with (out/filename).open("xb") as stream:
                stream.write(data)


if __name__ == "__main__":
    main()

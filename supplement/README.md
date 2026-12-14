# Exact verification for Erdős problem 272

Devin O’Keefe, Independent Researcher. Version 1, 14 December 2026.

The original [text and data](article/LICENSE) are licensed under CC BY 4.0.
The original [Python and Rust software](check/LICENSE) is licensed under MIT.

This is the computational supplement to *A sharp bound for families
with arithmetic progression intersections*. It is intended
for use with the mathematical proof in the accompanying manuscript.
The claim concerns distinct subsets of an interval of n integers,
with n positive. Every two different members must meet in a nonempty
arithmetic progression. The proposed maximum is

    B(n) = 1 + n(n-1)/2 + floor((n-1)/4).

To check a particular argument, look up its section or result in the
[verification index](article/INDEX.md). It links the computations to the
paper and lists the compressed inputs by order. The [proof guide](PROOF.md)
gives a reading order, including the conditional uses of the pair theorem.
The [data inventory](DATA.tsv) gives sizes and record counts.

The [two-page overview](article/overview.tex) explains the construction
and the counting argument. The [typesetting instructions](article/README.md)
cover both the overview and [the manuscript](article/main.tex).

Section 3 gives the deduction of the theorem and the table of cases.
Section 12 explains the certificates, including the example on 13
sites. The supplement checks the finite inequalities and exhaustive
enumerations. The mathematical deductions require a reader.
Section 23 gives the separate stability theorem and the sharp bound
for families without a common point.

## Full replay

Extract all files into a new directory. In that directory run

```sh
python -I -B -S verify.py
```

On systems using `python3`, substitute that name. To run up to four
stages at once use

```sh
python -I -B -S verify.py --jobs 4
```

A complete pass requires a zero process exit status and the line

```text
All 13 verification stages passed.
```

An exception, interruption, timeout, nonzero return code or missing
stage means that the replay is incomplete. No previous logs or
checkpoints are read. All stages must pass. The driver identifies
each line of output by stage. To save a transcript, redirect the
output to a file outside the `check` directory. Output order depends
on the number of jobs and the machine. The following is one
way to save and then check a complete transcript.

```sh
python -I -B -S verify.py --jobs 5 > replay.log
python -I -B -S review.py --log replay.log
```

Run the second command only after the first returns successfully.
The log check compares the input manifest digest and verifies the
sequence of stage starts, end markers, file receipts and final counts.
A transcript is a record of a run. It cannot replace a fresh run or
authenticate the computer that produced it.

### Environment

Use a 64-bit system, CPython 3.12 with its standard `lzma` module,
and a recent stable Rust toolchain with the native linker installed.
Use a writable temporary directory where new programs can be executed.
The reference configuration is CPython 3.12.10, rustc 1.99.0, edition
2021, target x86_64-pc-windows-gnu. The source is intended for other
64-bit systems as well. With those tools already installed the
verification requires no downloads, package manager, network service,
optimization library or proof assistant. All Rust sources use the
standard library. No executables are supplied.

Allow several CPU hours for the full run. On a machine with several
available cores the long jobs can overlap. Start with fewer simultaneous
stages if working memory is limited. The stages have unequal
durations, so the parallel speedup is limited by the longest one.
The stages on minimum sizes four and five and orders 80 through 999
are among the longest. Allow several GiB of available RAM for a
serial run and proportionately more for parallel execution. The
per-stage guides give timing and size information. To avoid contention
reduce `--jobs`. This affects only scheduling.

`verify.py` checks SHA-256 file digests before and after the run. It
rejects unlisted verification files and runs each stage in its own
working directory. It clears Python environment overrides, disables
site initialization, directs bytecode reads to a fresh directory and
disables bytecode writes. Rust compilation uses optimization with
integer overflow checks. All processes run locally. Do not use `-O`
or `-OO` with Python. In particular, Python assertions are part of
the verification.

### Quick checks and diagnosis

```sh
python -I -B -S verify.py --list
python -I -B -S verify.py --integrity-only
python -I -B -S verify.py --only initial common
python -I -B -S verify.py --only pairs three --jobs 2
```

These commands list the stages, check file integrity, or run selected
parts. The integrity check catches transfer or editing errors. It does
not authenticate the sender or establish mathematical correctness.
The first two stages take much less time than most others. For a
particular stage, for example, `python -B -S check/initial/check.py`
runs the mathematics directly, bypassing the release manifest. The optional
parameters in the stage guides are for inspecting separate parts.
Use the top-level invocation without `--only` for a full replay.

## Consistency checks

```sh
python -I -B -S review.py
python -I -B -S inventory.py
```

Every arithmetic replay runs both checks before launching stages.
The first follows the two TeX documents and checks input filenames,
labels, references, bibliography, the final deduction table and
the stated order and minimum-size ranges. It compares omitter
thresholds across the main tables and their implementations, including
the extra allowance needed to restore deleted rows. It checks a declared
proof order against cross-references, with explicit treatment of
changes in hypotheses inside the link argument. It compares the
generated guide to `PROOF.md`, checks local paths and documented
commands, checks section titles and result numbers in the verification
index, locates the named routines and compares the index of compressed
files with the expected inputs.
Implicit mathematical uses and the justification for each reference
are questions for the reader.

The second script reads all 92 compressed files using a separate
parser. It checks sizes, record boundaries and counts, including
the direct and conditional totals printed for the seven large-order
intervals. In the arithmetic replay, reaching the end of each expected
file produces a receipt. There is one additional receipt for the
worked example in `check/teen/L13.xz`. Each stage must complete its own
mathematical checks, return successfully and print its terminal message.
The `--write-map` and `--write-index` options of the two consistency
scripts are for preparing a revised edition only.

## Proof map

Each folder under `check` has a `README.md` describing the mathematical
assumptions, source files, coverage and data format. File paths in the
mathematical sections of the manuscript are relative to `check` unless
a particular folder has already been specified.

| Stage | Sections | Main use in the proof |
| ----- | -------- | --------------------- |
| [initial](check/initial/README.md) | 2, 13 | Common-point bound, signed matrix and clique bounds through order 12 |
| [common](check/common/README.md) | 4, 5, 6, 14 | Grid ideals, retained progressions, private exterior pairs |
| [bridge](check/bridge/README.md) | 9 | Minimum at least four, a site with large omitters at orders 15 to 675 |
| [infinite](check/infinite/README.md) | 10 | Continuation from 676 and all minimum sizes at least four from 1,000 |
| [star](check/star/README.md) | 11 | Unrestricted short members through one site with large omitters |
| [pairs](check/pairs/README.md) | 14 | Two-site transversals, including families with actual pairs |
| [teen](check/teen/README.md) | 12, 15, 16 | Orders 13 to 19, repeated triples, part of the triple case through 27 |
| [twenties](check/twenties/README.md) | 16, 18 | Repeated triples in quartets and short-member tests at 20 to 27 |
| [three](check/three/README.md) | 19 | Short links from order 13, triples from order 28 and the one-site estimate for pairs |
| [five](check/five/README.md) | 17 | Minimum at least five at 20 to 36 and minimum five at 37 to 79 |
| [six](check/six/README.md) | 20 | Minimum at least six at 37 to 79 and bounds on a common initial pair |
| [four](check/four/README.md) | 7, 21 | Intrinsic triples, minimum four at 28 to 79 and tests at 24 to 27 |
| [large](check/large/README.md) | 8, 22 | Minimum at least four at 80 to 999 |

The stages can execute in any order. Their mathematical dependence
is finer than the folder names. Only from order 52 does `pairs`
use the conclusion of `three:center`. At smaller orders it uses
the inequalities of `three:reserved` or the separate `three:shortpair`,
both independent of the full pair theorem. Similarly, auxiliary inequalities proved in
the minimum-four section can be used without its final proposition.
The file imports used by each check are local to this supplement.

## What is being checked

Each bound is either calculated from its definition or verified by
an inequality with a proof in the manuscript. In particular, the
compressed `.xz` files contain choices of parameters, partitions and
integer multipliers. The readers use JSON or the integer formats
specified in the corresponding guides. The checkers reconstruct
constraints, check coverage against independently generated domains
and bound residual coefficients with the required sign. A solver may
help discover the multipliers. Its status and the history of its search
are irrelevant to verification. The inputs contain no pickled objects
or executable expressions. In the geometric and graph arguments the
checkers directly enumerate the cases left by the proved reductions.

For an example with small integer weights run

```sh
python -B -S check/teen/example.py
```

This verifies the example in Section 12 by inspecting every subset.
The central chart in `check/teen/L13.xz` has both pivot limits set to 6,
period 12, denominator 32 and row value 7. The 914 positive gains
have the following distribution.

| Gain | 1 | 2 | 3 | 4 | 5 | 7 |
| ---- | - | - | - | - | - | - |
| Count | 122 | 50 | 407 | 248 | 22 | 65 |

Each of the 419 records gives a multiplier, a right side and the lists
of positive and negative terms. In this chart indices 1 through 8191
denote rows. Negative indices denote hulls. In either case the absolute
value is a bit mask, with site i contributing 2^i. Indices 8192 through
8203 denote the twelve residue choices modulo 12. The index sign and
the coefficient sign play different roles. Thus `[143, 0, [85], [-85]]` gives
weight 143 to the inequality that selecting the row {0,2,4,6}
activates its hull. The full replay includes the example.

Python integers and rational numbers, and Rust integer and bit-set
calculations, determine the bounds. Floating-point wall times are
diagnostic only. As in a conventional computer-assisted proof the
mathematical reductions, their implementation, the language runtimes,
compiler and machine require scrutiny. The code is a finite verifier,
not a kernel proof of the theorem. The separate partial Lean development
builds on the unpublished *Erdos 272 Formalization Project* developed
with Neon and on the Formal Conjectures statement cited in the paper.
It supplies no premise for this proof.

The author used OpenAI Codex (GPT-6), Anthropic's Claude Fable and
Google's Gemini 4 Neon to develop and check the proof. The introduction
describes the scope of this assistance.

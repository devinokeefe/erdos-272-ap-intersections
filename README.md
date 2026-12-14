# A sharp bound for families with arithmetic progression intersections

**Devin O’Keefe** · Independent Researcher · Preprint, 14 December 2026

[Read the paper](https://zenodo.org/records/25211062/files/Erdos272-v1.pdf?download=1) · [Zenodo record](https://doi.org/10.5281/zenodo.25211062) · [Verification index](supplement/article/INDEX.md) · [Proof dependencies](supplement/PROOF.md)

How many distinct subsets of $n$ consecutive integers can we choose if any
two different sets must intersect in a nonempty arithmetic progression?
Singletons and pairs count as progressions. The sets themselves need not
be progressions.

The preprint proposes a computer-assisted proof that the maximum in
[Erdős Problem 272](https://www.erdosproblems.com/272) is

$$
1+\binom{n}{2}+\left\lfloor\frac{n-1}{4}\right\rfloor
\qquad (n\geq 1).
$$

Szabó constructed a family of this size. Yang conjectured it was optimal.
The paper also studies families close to the maximum. For $n\geq 14{,}400$,
it gives the sharp bound $1+\binom{n}{2}$ when no point belongs to every set.

## Reading the proof

Section 3 of the [preprint](https://zenodo.org/records/25211062) explains
how the cases fit together. Section 12 works through a certificate on
13 sites. Section 23 proves the stability result.

The [supplement](supplement/README.md) contains the exact files deposited
with version 1, including all 92 compressed inputs. The
[verification index](supplement/article/INDEX.md) links results to their
checkers. The [LaTeX sources](supplement/article/main.tex) and the
[two-page overview](supplement/article/overview.tex) can be built using
the [typesetting instructions](supplement/article/README.md).

## Checking the computations

From the repository root, first check the files with 64-bit CPython 3.12.

```sh
cd supplement
python -I -B -S verify.py --integrity-only
```

This compares 302 files against the manifest. For a shorter mathematical
check, run `python -I -B -S verify.py --only initial common` in the same
directory. This covers two of the thirteen stages.

For a full replay, use a Python installation with `lzma`, a recent stable
Rust compiler and a native linker. Allow several CPU hours and several GiB
of memory. No network access is required once the tools are installed.
From `supplement/` run

```sh
python -I -B -S verify.py > replay.log
```

Check that the command exited successfully and the last line is
`All 13 verification stages passed.` Then check the transcript with
`python -I -B -S review.py --log replay.log`. For parallel execution and
troubleshooting see the [replay instructions](supplement/README.md).

The programs check finite inequalities and enumerations. The mathematical
reductions require separate scrutiny. There is no complete Lean proof.
Reports of gaps, counterexamples and reproducibility problems are welcome.
Please identify the section or stage and the version you checked.

## Research and verification records

The [timeline](records/TIMELINE.md) traces the candidate proof through
publication. The [verification records](records/README.md) include two
full runs of an earlier package, a two-stage run of the published ZIP and
a script for comparing the recorded results. All arithmetic programs and
92 compressed inputs agree across the two versions.

## Citation and licences

Devin O’Keefe (2026). *A sharp bound for families with arithmetic progression
intersections*. Preprint, version 1. Zenodo.
[10.5281/zenodo.25211062](https://doi.org/10.5281/zenodo.25211062).

The [archived ZIP](https://zenodo.org/records/25211062/files/Erdos272-verification-v1.zip?download=1)
contains the contents of `supplement/`. The [SHA-256 digests](ZENODO-SHA256SUMS)
refer to the original Zenodo PDF and ZIP.

[CC BY 4.0](supplement/article/LICENSE) covers the original text and data.
[MIT](supplement/check/LICENSE) covers the original Python and Rust software.

I used OpenAI Codex (GPT-6), Anthropic’s Claude Fable 5.2 and Google’s Gemini
4 Neon extensively to develop and check the proof. Codex also surveyed the
literature, wrote verification code, generated certificates and drafted the
manuscript. I take responsibility for the conclusions.

# Minimum size at least six

This directory verifies the finite calculations of the section on minimum size
at least six for orders 37 through 79. The final claim is Proposition
`six:bound`. Lemma `six:gain6` and Proposition `six:prefix` also rule out
some smaller minima with a common pair in a short prefix.

Run the entire section from the supplement directory with

```text
python -B -S check/six/check.py
```

The script also accepts the absolute or a relative path from another
working directory. Use Python 3.10 or newer, assertions enabled, and a
recent Rust compiler with the 2021 edition. No third-party Python packages,
Rust crates, input receipts or network access are used. Rust programs
are compiled with checked arithmetic in temporary directories via
`common/launch.py`. Workers which answer multiple queries are attached
to a single Python process. Before reporting success the driver checks
their exit status and requires that no output be left over. All
calculations use integers.

## Separate runs

The five stage names below are optional arguments after `check.py`.
Omitting all names runs all stages. Giving one or more names runs just
those stages, in order. Each can be run independently in a separate process.
To verify the section, require successful termination of all five.
Allow about an hour for the five stages in sequence. In a test using
Python 3.12 and Rust 1.99, approximate times for the stages below were
2, 12, 10, 15 and 21 minutes. Allow at least 1 GB of memory per job.
Timings and memory usage depend on the machine.

* `basic` verifies the rooted charges in `root.rs`, the order 37 and
  38 comparisons, the common-pair bound through order 49 in `prices.py`,
  and the first three general reductions of `prefix.py`.
* `broad` uses `coverage.short` for the remaining short-prefix reductions
  at minima four and five and `coverage.upper` for Lemma `six:upper`.
  The cases from `coverage.tall` are the longer omitter bounds and
  cases without a distinguished intersection at minimum six.
* `seven` verifies Lemma `six:sevens` using `seven.py`. The deletion
  of the sixes is accounted for both in the contact bound and in the
  available intrinsic triples.
* `early` and `late` use `narrow.py` for the remaining distinguished
  intersections of sixes at orders 39 through 45 and 46 through 61,
  respectively. The threshold pairs here are exactly those shown in
  the last two-threshold calculation of the paper.

The stage names split the arithmetic only. In particular the last four
stages use lemmas whose finite checks are in `basic`. The main output
records bounds or counts of calls to the auxiliary inequalities.
No output file is read back as a premise.

## Verification map

- `shapes.rs` lists by translation all crooked sets with intrinsic count
  below a supplied threshold. This search is pruned by necessary
  inequalities on the longest progression, then by counting triples
  with impossible hulls. The test at each completed set uses an exact
  count. `color.rs` expands the translates and bounds the total shortfall
  by weighted first fit. `prices.py` also checks the special normalized
  list at order 49 and implements the one-dimensional bounds on the
  genuine counts from `pitch.rs`.
- `root.rs` enumerates extensions of a rooted set below the required
  private-pair weight, pruning by skipped hull positions.
  `holes.py` contains the weights and implements the resulting bound on
  vacancies among the ordinary intervals. `raises.py` checks the extra
  rooted weights used in increasing a tariff across a common site.
- `bands.py` implements the block schedules, scalar inequalities, and
  the two counts for minimum members. It subdivides intervals of possible
  ordinary counts and strengthens their necessary conditions. Its
  parameters are upper bounds for the two omission thresholds. Actual
  omission witnesses can be shorter than the tail minimum.
- `area.py` and `area.rs` bound the one-deletion population by required
  missing rectangles in three grids. The program checks the set of
  pivot and phase choices independently by counting their available
  interval slots. `located.rs` removes candidates from an intrinsic
  catalogue only when the required genuine rows cannot coexist with
  that candidate. `seven.locate` passes groups of ordinary bins to it.
  `narrow.py` uses one- and two-row genuine compatibility to price the
  one-deletion population at a fixed pivot, with optional restrictions
  modulo six.
- A call returning an empty list of bins means every integer possible
  ordinary count was excluded in the relevant case. No strength is
  inferred from incomplete convergence, from a limit on the number of
  iterations, or from assuming any optimization is exact. A surviving
  bin at the end of a case causes an assertion failure.

## Other sections

The direct imports require sibling folders `common`, `four`, `five`
and `large` on the same directory tree. Keep the containing `check`
directory intact. The global argument uses the following separate results.

- The common-point, private-triple, residue-line stock, sparse and block
  lemmas and the large-omitter bounds for minimum at least four.
- Lemma `five:six` supplies the three integer upper bounds at orders
  37, 38 and 49. Their proofs, including verification of all input
  certificates, are part of the **five** check. The comparisons here
  use those bounds as proved statements.
- The bounds `labels:bound` and `large:corners` use `four/labels.py`
  and `large/labels.py`. The nonunit restrictions use `five/native.py`
  with the original omission witnesses. The final coloring invokes
  `five/chart.py`. The optional mark estimate in `bands.py` is for
  applications in other sections, not one of these five stages.

## Arithmetic limits

All finite loops in Python use arbitrary precision. Rust signed masks
are unnecessary. The two mask bounds are 120 sites for the catalogue and
79 for the compatibility calculations, represented in 128 bits. Shifts
in a mask test deliberately discard terms beyond the last possible
predecessor. Every shift distance is below the word width.

* The rooted search uses at most 478 signed offsets in four 128-bit
  words. A continuing branch has charge at most 11. All hull indices
  and weight operations fit signed 32 bits, and the largest recorded
  search count is below half a million.
* The catalogue uses at most 120 sites. Its largest cross products in
  the run test are bounded by `binom(120,3) * 120^2 / 4`, below
  the signed 32-bit limit. Site, difference and gcd operations are
  smaller. Both weighted colorings sum in unsigned 128 bits. Each
  weight is below `binom(120,3) + 1`, and at most one weight per entry
  in an addressable vector is used.
* The common pitch routine accepts line lengths up to 240 and prices
  up to 1000. A grid has fewer than 58000 cells, and each pair cost
  is at most its distance by the divisor sum of the totients.
  Signed 64-bit scores therefore suffice.
* For the label grids and conditioned debit a single line has at most
  `79*80/2` intervals. Nonunit lines have at most `40*41/2` each and
  there are at most 18 nonunit pitches. Counts and endpoint increments
  fit the 16-bit types used. There are at most 26 source residues for a
  label, fitting 32 bits. For grid scores the absolute value is bounded
  by `700*79^2 + 100*79*26`, within signed 32 bits. Incoming source bits
  are shifted only when the destination pitch is within the same limit.
  The Python entry points check all dimensional prerequisites.

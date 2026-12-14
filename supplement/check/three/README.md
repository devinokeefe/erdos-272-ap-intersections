# Families containing a triple

From the supplement directory run

```
python -B -S check/three/check.py
```

From elsewhere, use the path to `check.py`. Python assertions must
be enabled. Use a 64-bit system with Python 3.12 or later and a recent
`rustc` on the search path. The test configuration used Python 3.12.10
and Rust 1.99.0. No third-party packages, network, solver, saved
witnesses or precompiled executables are used by this driver. Workers
are compiled into temporary directories on demand. The Rust edition
is 2021, with optimization and overflow checks enabled.

The program reports counts at intervals. Completion with exit status
zero, including successful worker exits, verifies the finite
inequalities. The reported counts are diagnostics, never inputs.
Allow roughly an hour for a serial run. Most of this time is
spent on the smaller orders in the last stage.

## What the calculation does

* `check.py` evaluates (T2) at orders 74 through 999. For 28 through
  73 it calls `empty.rs`. That program tries the three patterns with
  no common site, computes contact bounds by subset recursion and
  branches on records of the ordinary right endpoint. Each reported
  pivot count is the number reaching the final interval recursion.
* `links.rs` concerns exactly one common site in the members of size
  at most three. It checks the large bins through order 999 and then
  each order from 28 through 239. The last four counts of detailed
  tests are **cumulative**. The small-order use of the pair result
  ends at 51. The formulas for the contact prices hard-coded in this
  calculation and in `marked.rs` are checked in `verify_prices`.
* The small-order call of `links.rs` checks the same contact prices on
  13 through 27 sites for a unique pair with a triple missing one
  endpoint, and on 20 through 27 sites for triples having one common
  point. Both use the full range of omitter sizes through n-3. The
  complete coloring in `four/graph.rs` is needed on 13 through 19 sites
  in the first case and on 20 through 27 in the second. The two cases
  have different targets since the pair is removed in the first.
* The common-pair test `short_books` on 20 through 27 sites uses lists
  M and Y in `four/` with the small-order lengths and retained minima
  from the text. It uses all pivots up to reflection. No saved bands
  or colorings enter this check.
* `ranges.py` proves the part with one triple or with a common pair of
  triples at orders 106 through 999. Each group uses the board at its
  largest order and the target at its smallest. The calculations
  follow the two sets of simultaneous price inequalities in the text.
* `prefix.py` handles the short prefix sharing a pair below size six,
  through order 36 and also at 37 for a sole triple. It uses the
  size-six occupancy lemma from the five-site section as an input.
  Its unit-price calculation also gives the allowances in
  `positions.six`.
* `positions.py` handles 28 through 105. It calls the six-site interval
  test on some threshold choices, then uses `positions.rs` with
  `geometry.rs` on all remaining choices. On a fixed board,
  `marked.rs` filters deletion sites against possible genuine counts.
  The ending stage applies the placement and coloring calculations of
  the four-site section to the remaining bands. Lists L, M, T and Y
  have the meanings in the final table of assignments. The last
  column counts groups where the combined test was followed by all
  six phase tests.

## Dependencies

This folder must remain next to the sibling folders in the package.
The driver imports `star.thresholds`, the grid, root and block
calculations in `common`, the price and placement routines in `four`
(including `four/graph.rs`), the native-pitch and coverage estimates in
`five`, the interval calculations in `six`, and the label, pivot,
triple and stock estimates in `large`. Some of these have their own
Rust workers. The separate verifications in the other sections
establish the common mathematical inputs, including the omission
thresholds, local tariffs and the occupancy bounds. In particular,
the common-site and large-omitter exclusions are applied at the
thresholds in the paper. This program does not check those lemmas
again. The results on pairs through order 51 enter the argument as
described in the text. In the unique-pair test through 27 only the
bound for several pairs is assumed. For minimum three at 20 through 27,
the twenties section supplies five or more triples through a common
site, excludes matchings through 23 and bounds the omitter sizes in
the common-pair branch through 22. At orders at least 1000 the proof
uses uniform bounds, including exact calculations in the `infinite`
and `star` stages.

## Integer arithmetic

Python uses integers throughout. An elapsed time printed by
`empty.rs` is only a diagnostic. The Rust calculations use integer
square roots and counts. Positive denominators and nonnegative
dividends are used for ordinary floors. Where a possibly negative
upper bound is halved or divided in a pruning test, truncation
toward zero only weakens the upper bound.

* `empty.rs` has at most 73 sites per 128-bit mask. Each line
  contains at most 2701 intervals and the nonunit counts summed
  over one residue per pitch are below 65536. Trial totals are
  accumulated in 64 bits.
* `links.rs` uses 128-bit masks through order 96. The link
  inequality with a square root uses 64-bit unsigned products.
  The remaining prices use signed 32-bit integers. The detailed
  board loop stops at 239 and the coarse calculation at 999.
* `positions.rs` uses signed 64-bit prices through order 105.
  It asserts the order is at most 57 before using the single-word
  site masks in `marked.rs`. Genuine membership masks there are
  multiword, with no restriction to the first word. Count tables
  distinguish all feasible thresholds and all extra sites on a
  board.

No total uses wrapping arithmetic. The driver checks the exit status
of its four workers. Additional helpers imported from sibling
sections run as documented there.

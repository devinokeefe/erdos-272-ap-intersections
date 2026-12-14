# Four-element members and two shared estimates

Run with Python 3.11 or later and a current Rust compiler. From the
supplement directory use

```sh
python -B -S check/four/check.py
```

The path to `check.py` may instead be absolute. The default is the
entire calculation. There are no data files, numerical dependencies,
training runs or downloaded inputs. The program builds the three Rust
sources in a temporary directory. Assertions must be enabled. A failed
test stops the program with an exception. Allow about two to three
CPU hours for the full calculation on a recent 64-bit processor.
The bulk of the time goes to graph coloring at retained minima four
and five. The stages below can also be run separately.

## Reading the checker

- `tariff.py` and `tariff.rs` verify Proposition `four:tariff` for a
  single crooked row of arbitrary diameter. The numerical table gives
  the goals, and every one is proved. Across 1,484 size and distance
  choices through size 56, 199 use the Rust calculation. Of these, 28
  are resolved by the global run calculation. The remaining searches
  visit 803,378 nodes.
- `labels.py` implements the two levels in Proposition `labels:bound`,
  including the coupled excess estimate. It also supplies the individual
  terms to `large/labels.py` for the joint calculation.
- `contacts.py` constructs every allowed contact list and bounds the
  charges in Section `four:charges`. In `tiny.py` the two strongest
  pair estimates use all shared terminal families at gap six up to
  reflection, a total of 5,795 families. Including reflections gives
  seven and two exceptions respectively.
- `geometry.py` counts ordinary intervals and nonunit progressions by
  position. `meter.py` gives the estimates on the total family before
  fixing a position. Ordinary count intervals are halved until excluded
  or of width at most six.
- `quartets.py` and `quad.rs` apply the parity count in
  Section `four:parity` to the remaining intervals in case V at
  orders at least 37. If the easier estimate suffices, no parity
  calculation is needed.
- `placements.py` and `graph.rs` implement Sections
  `four:graph` and `four:finite`. A graph query returns the number
  of colors and the largest possible genuine count in each color.
  An abandoned complete-list query supplies no bound. An unresolved
  calculation without congruences can be replaced by the six separate
  congruence calculations. Each one must then pass. At large omitter
  sizes the checker may start with each possible short-row site
  separately, keeping only those requiring the six calculations.
  If necessary it repeats a calculation with the full list of sites.
  Greedy coloring need not improve when the vertex list shrinks.
- `check.py` selects the ranges and performs the joins. The short-list
  reductions in `four:lists` use the independently verified gains of
  Lemma `five:six`, reproduced in the function `short`. The other
  cross-references in this section also require their own proofs or
  calculations in the companion package.

## Stages

The following commands select parts of the calculation.

```sh
python -B -S check/four/check.py --tariff-only
python -B -S check/four/check.py --short-transversal
python -B -S check/four/check.py --lower
python -B -S check/four/check.py --retained 4
python -B -S check/four/check.py --retained 5
python -B -S check/four/check.py --retained 6
python -B -S check/four/check.py --verbose 24 27 37
```

The tariff test runs first even when only a subset of orders is
selected. The second command verifies the L calculation in
Lemma `four:lower`(iii), with just the added triple and first threshold
four. The third includes all the other calculations for that lemma,
including the D and T alternatives at 27. The next three cover
Proposition `four:bound`. The integer following `--retained` is the
cutoff used in counting the retained members, not the true minimum
of the original family, which is four in that proposition. Optional
positional arguments select particular orders. Using `--verbose` prints
an additional progress line at each pivot.

In the output a case is a choice of contact pattern group and omitter
threshold, before enumerating the lists. The end columns count cases
reaching the graph step, remaining count boxes, graph calls after
caching, and the largest accepted initial complete-list color count
(zero if unused). These diagnostics do not enter the proof.

The default invocation compares the actual cases with a second listing
of all required quadruples of order, retained minimum, contact pattern
and omitter threshold. At orders 24 through 27 there are 19 cases with
option `--short-transversal` and 19 with `--lower`. At orders 28 through 79
there are 1,020, 1,435 and 728 cases with retained minimum four, five
and six, respectively. The expected final total is 3,221.

## Dependencies and arithmetic

The companion subdirectories `common`, `five`, `six` and `large` must
be present next to this one. In particular this stage imports
`common.launch`, `common.grids`, `common.blocks`, `five.marks`, `five.native`, `six.holes`,
`large.labels`, `large.pivot` and `large.triples`.
Programs using the shared estimates call them from the same package.
The driver checks that each worker exits successfully and has no
unused output before reporting the result.

Python uses unbounded integers, integer division and integer square
roots. The large value `INF` in the count bounds merely omits an
estimate, and exceeds any relevant target or clipped total in the
tested strict families at the first size above the proposed bound.
Rust compilation uses `-C overflow-checks=yes`. Use a 64-bit host.
The graph has at most 62 sites and all board masks fit in 64 bits.
The shared routine in `graph.rs` also accepts minimum three. An optional
14th integer, used in `pairs` and `three`, is a mask which each row in
the complete vertex list must meet when that mask is nonzero. The
filter applies only after generation and does not remove any genuine
option from a rank upper bound.

An optional 15th integer is used only by `twenties/cover.py`, with
the 14th integer zero. It requires at least that many distinct
quartets containing one AP triple. For each possible triple the
checker determines the possible fourth sites for each retained row.
It also checks that a retained row and a proposed genuine member
have enough such sites in common. The reply is an upper bound on
the number of one-deletion rows, maximized over all triples.
See [the common pair calculation](../twenties/README.md).


Shifting an AP candidate left and intersecting with the original
mask needs only bits inside that mask, so high discarded bits have
no effect. The masks of possible genuine rows are vectors of
64-bit words with unused final bits zero. Each rank is bounded by
the total number of progressions, below the cube of the order.
The parity calculation uses 128-bit board masks on at most 80
sites, with signed 32-bit counters for sums and differences of
at most a constant number of interval counts per pitch. Temporary
products in its interval counts are below 10,000. In the tariff
search sizes never exceed 30, coordinates are signed integers after
the denominator-clearing scale in the proof, and integer arithmetic
is checked for overflow. A compiler or execution failure cannot
result in an accepted check.

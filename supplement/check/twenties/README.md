# Repeated triples and orders 20 to 27

## Replay

Run the following from the paper directory. An absolute path to
`check.py` works in any working directory.

```sh
python -B -S check/twenties/check.py
```

Use 64-bit Python 3.10 or newer with the standard `lzma` module and
a 64-bit Rust compiler supporting edition 2021. Put `rustc` on the path.
The checker requires enabled assertions and refuses Python's `-O` option.
It compiles Rust sources with overflow checks in temporary directories.
No network, LP library, saved binary or output log is used. A successful
run ends with `twenties passed`.

The 14 XZ streams contain 28,431,060 bytes. The driver prints cumulative
elapsed times after each order. Allow about 15 minutes on a modern CPU
and 2 GB of free RAM for a sequential run.

## Scope and dependencies

This directory supplies the finite calculations in the sections
*Repeated triples in four-site rows* and *Orders twenty to twenty-seven*.
The final common-pair calculation imports the placement and graph
routines in `four` and their dependencies. It runs only the additional
tests described below. The proof also uses separate results and checks
in the following sections.

* `pairs` gives the bound when a pair is present. In a strict family of
  minimum at least three, replacement then gives two avoiders of any pair.
* `teen` checks the two repeated triples at 15 to 19, and the exclusion of
  three triple members with empty common intersection through 27.
* `five` supplies the quartet inequalities at 20 to 26, the bound for
  minimum at least five, and the bound on small rows sharing a pair.
* `bridge` gives the shortest omitter thresholds for the saving of four at
  24 to 27. `four` provides the ordinary and prescribed-triple estimates
  for those orders in its lower-order lemma. These have separate switches
  `--lower` and `--short-transversal` in `four/check.py`.
* `three` proves a conditional estimate at 20 to 22 for one or two
  common sites among the triples. Here the short omitter estimate
  supplies its hypothesis. The finite test of the conditional
  statement is called from `three/check.py`.

The argument leaving four places to spare at 20 to 23 makes no strictness
assumption. In particular, the `price` and `supports` tests used there
have no condition on the number of rows avoiding a pair.

## Files and coverage

The driver `check.py` first runs the short enumerations. These use
no supplied data. `matching.py` tests word families via local order
patterns. `repeat.py` verifies the integer degree inequality for a
linear collection, the bound on small rows through a pair, and the
bound on the omitted gains for two prescribed labels.

The driver then constructs each board and conducts the following
tests. Names in the first column are the file stems before the order
and part number in `data`.

| Stem | Orders | Check and interpretation |
|---|---|---|
| `price` | 20-22 | `light.py`, arbitrary site, restore ten per triple through it |
| `double` | 20-23 | `double.py`, two repeated quartet triples sharing one site |
| `supports` | 21-27 | `support.py`, short rows and prices of omissions |

The `double` calculation uses `contacts.py` for the objective and
`occupy.py` for bounds on the number of crooked rows avoiding one
of the triples. Some inequalities use another pair of repeated triples
that has been excluded earlier. The verifier records each such dependence
and checks that all deductions can be made without circularity.

The `supports` file levels are 1 for a single site (23-27), 2 for
a pair (21-23), 3 for an AP triple (21-23), and 5 for the unrooted
quartet estimate at 23.

Each verifier enumerates the required positions independently of the
data. Restricting to a lower half of the pivots or to reflected
representatives uses the corresponding rule in the text. Completion
requires coverage, including both branches of any split.

## Additional common-pair tests

The final stage can also be run separately.

```sh
python -B -S check/twenties/cover.py
```

The tests in `cover.py` retain rows from size five and rerun the
position calculation described in `four`, including graph generation.
They read no certificates. In each line the printed counts give
the number of thresholds s, the ordinary graph requests after local
caching, the number of deferred bounds, and the additional graph
requests after caching.

* `DN`, `DF` use the target M at 27 with r=s=5. In DN the
  quartets share a pair but no triple. In DF at least five share
  a triple and the alternative in which every quintuple contains
  or avoids it has already been excluded.
* `TN`, `TF` use the target M-4 at 25 to 27 with r=5 and
  s ranging from 5 to 8 in the presence of a prescribed triple T.
  In TF at least fifteen quartets contain T and all do. In TN
  the quartets share a pair in T but some quartet misses its
  third site.

When using DF or TF, the supplementary predicate in `four/graph.rs`
requires any row and any compatible genuine member to leave enough
labels on a single AP triple. The optional fifteenth input field is
the positive lower bound on the number of labels. Set fields 12 to
14 to zero. The result in this mode is a single integer bounding
the number of crooked one-deletion rows. For every viable AP triple
take the smaller bound obtained by coloring with and without the
genuine members, then maximize. Skipping the second coloring if
the first already gives at most the running maximum has no effect
on this maximum.

A callback in `four/placements.py` records the required upper bound
on this count for an individual total still to be excluded. Every
record is checked, either separately or under weaker lower bounds
on the genuine counts shared by several records, before accepting
the placement.

## Exact inequalities

`board.py` computes the AP hull of each triple by the gcd of the gaps.
`census.rs` implements the two submask sums of the paper, including
the single-site counts for marked sites. Each partial sum is a difference
between two counts of triples, so has absolute value at most 2925.
Signed 16-bit integers suffice. A row sent to Python has a mask of
at most 27 bits and at most five bits of cost. Clique checks in Rust
use 32-bit masks and bounded table indices. Greedy completion uses a
bit matrix with at most 20000 rows. It only proposes further terms.
The same validation applies to completed lists and lists given in full.
The worker validates every pending request before its final exit code
and the end of its output stream are checked.

All pricing arithmetic uses unbounded Python integers. For each chart
the checker reconstructs gains, activation costs and allowed inequalities.
A rule has weight \(w>0\), integer right side \(b\), and lists \(P,Q\)
of variables with repetitions. It means
\(\sum_{i\in P}x_i-\sum_{j\in Q}x_j\le b\).
Multiply the objective by its denominator, subtract each weighted left
side, and add the weighted right sides to the constant. Bound each
remaining coefficient by multiplying its positive part by the variable's
upper bound. `prices.py` stores residual coefficients with this sign.
`support.py` and `double.py` store their negatives. The latter includes
the upper bound \(n-3\) on each of the two slacks. No computed objective
value is read from a file.

## Reading the supplied integers

`archive.py` reads concatenated blocks in XZ streams named
`<stem><order>-<part>.xz`. In the uncompressed stream all fixed-width
integers use little-endian byte order. Each block starts with a
32-bit unsigned byte length and that many bytes of JSON containing the
positions, choices of prices, and positive denominator `den`. The field
`_` gives two integers \(r,d\), the number of inequalities and the
vocabulary size. The remaining columns in order are

1. \(d\) signed 64-bit variable names,
2. \(r\) signed 64-bit weights,
3. \(r\) signed 32-bit right sides,
4. \(r\) unsigned 32-bit positive list lengths and then \(r\) negative
   list lengths,
5. all the zero-based vocabulary indices, one rule at a time,
   positive list followed by negative list. These are unsigned 16-bit
   indices for \(d\le65536\) and unsigned 32-bit indices otherwise.

For \(N=2^n\), positive names below \(N\) are row masks.
Negative names of absolute value below \(N\) are hull masks with
their sign reversed. Names starting at \(N\) represent residues,
and larger ranges are local auxiliary variables defined by the
particular test.

The fields `lo` and `hi` give the inclusive pivot interval. The fields
`T`, `U` and `support` are masks. In `price`, `c` gives the chosen site.

When `fill` is 1, complete the encoded cliques using the reconstructed
row list in decreasing gain order, breaking ties by increasing mask.
When it is 2, use only the row masks named in the vocabulary and take
them in increasing order. Without this field use the lists directly.
The eligible cliques have right side one, no negative terms and only
row or hull indicators. In either completion a further row must be
incompatible with every current row, and must have a nonempty crooked
trace on the hull if one occurs. Completion is optional for the
mathematics. Removing or changing any proposal can only supply a
different list for the full validation and arithmetic checks.

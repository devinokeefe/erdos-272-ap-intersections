# Finite boards of orders 80 to 999

This is the verification for the proposition at the end of the section
on finite boards with minimum at least four. It assumes a legal family
strictly above the claimed upper bound. The common-point and
large-omitter results give the initial bound on the second prefix
threshold. No conclusion of the finite tests on smaller boards is
used here.

## Running the check

From the top of the supplement directory run

```
python -B -S check/large/check.py
```

Alternatively supply the absolute path to this file from any working
directory. Use Python 3.11 or later with assertions enabled, the standard
library including `lzma`, and Rust 1.84 or later on the search path.
The checker compiles the Rust helpers in temporary directories.
No optimizer is needed.

The checker verifies consecutive inclusive order intervals. A successful
run reports the cumulative counts of verified tests after each file.
Allow about one to two hours for the full single-process run on a
recent desktop. Use the counts below to compare runs.
For the complete arithmetic on this range run
`python -I -B -S verify.py --only large`. This checks the inventory
as well as all seven intervals.

The other required results have their own checks in this package.
The direct calls here use

* `common/launch.py` for final checks on all persistent workers,
* `common/grids.py` and `common/blocks.py` for gap corrections and
  assignments to blocks,
* `four/labels.py` for one-deletion prices, and `four/tariff.py`
  for the intrinsic triple table,
* `five/marks.py` and its Rust helper for the strip refinement,
* `six/holes.py` for the premium lists and `six/prices.py` with
  its Rust pitch, shape and coloring routines for alternate triple prices.

These calls evaluate the bounds for the specified parameters. The
proofs of the intrinsic table and the premium lists themselves use the
separate finite checks in the four and six sections. The global
verification also includes the large-omitter lemmas.

## Contents of the data files

Each file contains an xz-compressed JSON list of triples
`[first,last,tree]`. For these orders pad the board to `last` sites
and use the target at `first`. Each count in the table applies to the
file in that row alone. Combinations include both direct exclusions and
the derivation of conditional lower bounds.

| File | Orders | Intervals | Combinations | Pivot tests |
| --- | ---: | ---: | ---: | ---: |
| `lower.xz` | 80 to 102 | 23 | 65379 | 120 |
| `inner.xz` | 103 to 151 | 26 | 92856 | 55 |
| `nearby.xz` | 152 to 200 | 25 | 62287 | 0 |
| `middle.xz` | 201 to 249 | 25 | 45237 | 0 |
| `center.xz` | 250 to 349 | 50 | 55571 | 0 |
| `west.xz` | 350 to 479 | 65 | 19124 | 0 |
| `east.xz` | 480 to 999 | 109 | 16714 | 0 |
| All | 80 to 999 | 323 | 357168 | 175 |

The list supplies suggestions for the verification. It contains no
accepted inequality values or coverage flags. Each recursive call
receives the current box, the target and any facts proved on that
branch. The coordinates of `bounds.Box` are the board length followed
by five pairs of inclusive lower and upper endpoints. In order, they
bound the actual minimum, the first prefix with at most one common
site, the first with no common site, the ordinary count and the
nonunit genuine count.

* `[i,v,A,B]` splits the range whose lower endpoint is at index
  `i = 1,3,5,7,9` at the integer `v`, into the part through
  `v` and the part starting at `v+1`. Check both subtrees.
* `["n",A,B]` separates two successive orders. The checker
  verifies the target for the smaller order and that there are no
  auxiliary facts to transfer. It takes off one padding site on that
  branch and uses the larger target on the other.
* `[]` is allowed only when range tightening or a proved implication
  gives an immediate contradiction. The leaf `["s"]` uses the stronger
  omitter threshold 28 for orders 152 to 249.
* `["p",T]` checks an integral combination. The list `T` has
  entries `[key,multiplier]` with positive integer multiplier.
* `["v",step]` is the separate ordinary interval test in
  `pivot.py` and `pivot.rs`. The step groups possible numbers of
  missing cells into intervals with conservative endpoint estimates.
* `["c",charge,p,level,T,child]` derives the indicated lower bound
  on deletion charge by checking `T` with its negation. At the
  indicated ordinary floor it uses `centers.py` and `centers.rs`
  to improve the total nonunit bound. Level zero uses the position-free
  estimate, level one the position search.
* `["w",charge,T,method,level,step,child]` derives a lower
  bound the same way, retaining it for any later overlap tests.
  The bits of `method` select vacancies (1), per-pitch nonunit
  ceilings (2), and the strip refinement (4). The checker combines
  vacancy lower bounds by maximum and pitch ceilings by minimum
  for the same cutoff. The step groups possible vacancy counts,
  and the level has the same meaning as above. See `tight.force`.

These instructions can be found by bisection and numerical linear
programming. At a box, propose a nonnegative dual combination for
population, round to integer multipliers and run the exact test.
If needed, instead minimize the clipped deletion charge subject to
strictness, and propose a combination including the contrary upper
bound for that charge. Try the resulting extra bounds before splitting.
The success of such a search has no bearing on the validity of a test
that passes the integer calculation.

## Price identifiers

The first integer in each key selects a family of inequalities.
The two sides are evaluated by `price` and `coefficients` in
`bounds.py`. A temporary charge instruction is `[9,k,q,w]` and
tests the upper bound `w-1` for the sum clipped at `q` on the rows
of size at least `k`.

| ID | Meaning and implementation |
| ---: | --- |
| 0 | Range length for an excess of ordinary or nonunit genuine rows |
| 1, 7, 8 | Clipped deletion sums from ordered witnesses or two intersecting witnesses, on all rows or a tail. The last uses the rough gap correction in `profiles.py` |
| 2, 3, 11 | Sums below a common-pair or common-site threshold, with the rough single-site version at 11 |
| 4 | One deletion, using `labels.py`. Negative level uses the broad individual allowance, 0 and 1 the separate bounds, 2 to 4 also `corners.rs` for simultaneous pricing |
| 5 | Several deletions, via `near.py`. The final flag selects the count or total cost, height zero means all sizes |
| 6, 10 | Intrinsic triples and genuine counts at integer prices. ID 10 allows a higher size floor on genuine rows. See `triples.py` |
| 12 | A common site of the short rows, using `root.py` and `root.rs`. Choose the combined bound, the ordinary and short part, or the nonunit part |
| 13, 21 | Triple counts with vacancy and nonunit information. The one- and two-deletion correction is in `two.py`. ID 21 also tests the complete alternate pitch assignment |
| 16 | Small size classes restricted by the allowed intersections, in `tight.sparse` |
| 17, 18, 24 | A common site through the first threshold, via `sites.py` and `sites.rs`. The three choices respectively use a count, a count plus clipped charge, or just twice-clipped deletion charge at the common site |
| 19 | Ordinary vacancy estimate on the two outer strips, from `five/marks.py` |
| 20 | Triple bound with a simultaneous coloring correction from the catalogue of low intrinsic counts |
| 23 | Ordered witnesses with the common site first and a higher minimum thereafter |
| 25 | Size counts from the classes of the full prefix and restrictions on distinguished intersections |
| 26 | One deletion, improving the missing interval count by covered vacancies |

Here are the parameter lists after the identifier, in the order used
by the checker. Write `x` for a lower size cutoff, `q` for a clipping
level, and `U,V` for prices of ordinary and nonunit genuine members.

* 0 takes 0 for ordinary and 1 for nonunit. IDs 1, 2, 3 and 11
  take `q`. IDs 7, 8 and 23 take `x,q`.
* 4 takes `x,level`. ID 26 takes `x,first` with `first` the least
  destination priced in the common rectangle. Its vacancy credit
  is for the prefix cutoff `a`, the current lower bound on `r`.
* 5 takes `x,height,q,weighted`, with `weighted=1` for the sum.
  ID 6 takes `U,V,cap`, and 10 prefixes this with `x`. IDs 13
  and 21 take `x,U,V,cap,low,high`. ID 20 takes `x,U,V,higher,single`,
  the last two prices applying at deletion distance at least two
  and exactly one respectively.
* 12 takes a choice 0, 1 or 2 in the order of the table.
  IDs 16 and 25 take the size and lower deletion distance.
  IDs 17, 18 and 24 take `q,U,V`. ID 19 takes
  `x,ordinary_floor,common_cutoff,step,mode`, with the last
  parameter selecting the charge or the linear combination
  of charge and count.

In IDs 13 and 21 a pair of positive core lengths selects an inclusive
two-deletion interval. Two zeros leave only the one-deletion correction.
The one-deletion cap up to 100 uses the reduced price with the half-length
subtraction. A cap above 100 encodes the full binomial price clipped
at that parameter minus 101. The vacancy check in `vacant.rs` uses the
rooted weights of `six/holes.py` on the diagonal square. Its parameters
are computed by `vacant.py`.

## Arithmetic and reproducibility

All Python bounds use integer or rational arithmetic. Square roots used
for rounding are integer square roots. In the triple calculation
`triples.py` uses units of one ten-millionth and rounds coverage
down. Every deficit column of a proposed combination is calculated
afresh. The division by the smallest coefficient is performed only on
a nonnegative right side and uses integer floor.

The six local Rust programs are built by `runtime.py` with overflow
checks enabled. They use bounded integral position loops. Corners uses
signed 32-bit costs on at most 150 sites. The scaled score of an ideal
has at most 150 times 49 profit entries of value 1000 and at most
151 squared divided by four cells of cost at most 1500. Its negative
sentinel is tested before addition. The other helpers use signed 64-bit
costs. The board limits are 375 for pivot, 240 for vacant, 249 for
sites and 999 for centers and root. Even the squared radical in pivot
is bounded by four times 375 to the sixth power. All square roots are
integer square roots. Larger integers, including all certificate
multipliers, stay in Python. Each request requires a numeric response,
so a failed calculation cannot silently yield zero. Before reporting
success the checker closes all persistent workers and tests for
unexpected output and unsuccessful exits.

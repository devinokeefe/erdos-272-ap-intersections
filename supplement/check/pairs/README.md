# A two-point transversal

From the supplement root use `python -I -B -S verify.py --only pairs`.
The direct command is `python -B -S check/pairs/check.py`. Allow tens
of minutes. The stage is split into `early.py`, `middle.py` and `one.py`,
each also runnable separately. The last line of the joint stage is
`PASS transversal pairs`.

The paper first adjoins a pair to the family if necessary. This is why
an actual pair suffices. The first twelve orders use `initial`. At
larger orders the proof also requires the common-point estimate,
the grid and contact lemmas, and the one-site estimates in `star` and
`three` in the ranges specified in the manuscript.

## Orders 13 to 27

* `star.rs` handles several incident pairs. It builds candidate rows and
  checks the edges and distinct endpoints of the constructed matching.
  It allows a genuine omitter, sorts the ensuing bounds and tests each
  possible prefix. Root reflection is used only for the placement.
* `two.rs` tests the triangle and the configurations with witnesses at
  both endpoints. It enumerates the contact traces, the simultaneous
  residue choices and ordinary interval decisions. For unresolved
  pivots it uses incompatible classes of explicitly generated rows.
  Placement totals are checked against the counting formulae.
* `both.rs` also tests the unique pair when all triples contain
  both endpoints, including the possibility of no triples. The argument
  in the next part applies down to order 13. Here some positions need
  the coloring in `four/graph.rs`, called by `early.py`. A candidate
  must meet the actual pair. In a mixed group the ordinary, nonunit and
  total genuine floors are minimized separately. All three lower bounds
  are therefore valid simultaneously. A failed enumeration supplies
  no bound. The 40 groups at order 14 give at most 94 retained members.
* The remaining case with all triples through one endpoint and at
  least one missing the other is verified in the `three` stage. The
  argument uses only the exclusion of several actual pairs at the
  same order. It applies the link test after setting the pair aside.
  This leaves the target B(n) for the retained members. Use the two
  stages together to check this part of the argument.

## Orders from 28

The cases here refer to the intersection of all members of size at most
three, including the pair.

* `long.py` checks the scalar estimates through 2,499 where required
  and the uniform calculation on 10,000 squares for orders from 1,000.
  Areas use the common multiple of 1 through 50 and exact integers.
* `empty.rs` checks the empty intersection at 28 through 57. After
  the initial stock bound and reflection, 617 placements need two
  triples. The code tests all 14,028,186 choices of the common
  exterior site and the two further sites. It verifies the product
  count separately at each order. Even when the pivot is an endpoint
  neither of the triples is filtered by a span test. There are 29,986
  uses of the final deduction from common intervals.
  `direct.rs` also checks the same assertion by generating every
  progression of length at least four as a bit set. It counts all
  458,955 placements before reflection, and tests the possible common
  interval counts one at a time where the basic bound fails. This
  cross-check shares the underlying inequalities but uses neither
  the rectangle routine nor the formula for a progression meeting
  two possible contacts. Its board masks require at most 57 bits.
* `both.rs` tests the case with both endpoints at 28 through 999.
  The respective continuations use the analytic inequalities and
  the scalar and area tests above.
* `one.py` generates support and deletion tables for `one.rs` from
  `common/grids.py` and `star/thresholds.py`. This checks a single common
  endpoint at 28 through 51. There are 5,191,512 initial parameter tuples.
  Of these 807,699 reach the comparison by pair count. The test of
  lengths leads to 74,850,647 applications of the inequality for
  repeated gaps. At 52 and above the separate single-site lemma in
  the section on triples applies directly. Only the smaller orders
  use the pair conclusion when proving that lemma.

`stock.rs` supplies slot and deduction counts. Other shared files are
`common/rect.rs` and `common/launch.py`. Numerical
bounds use integers, or exact fractions in `long.py`. Early masks have
at most 27 bits in a 32-bit or wider word. Wrapping negation in a
low-bit extraction implements the identity for an unsigned power of
two. Counts for the larger orders use signed 64-bit arithmetic with
overflow checks. The Rust programs are compiled from source during
the check. No optimizer or stored binary is used.

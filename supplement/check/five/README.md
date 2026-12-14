# Bounds at minimum five

Run this stage from the supplement directory with

```
python -B -S check/five/check.py
```

The script resolves the remaining paths relative to itself and can also be
run by absolute path from another working directory. It needs standard
Python, including `lzma`, and the stable Rust compiler. Assertions must be
enabled. Each Rust program is built from source with optimization and
overflow checks in a temporary directory. No network, external solver,
floating-point estimate, or stored output from a check is used.

Optional arguments are board orders. For example, `check.py 20` runs the
whole small-board stage, while `check.py 37 50` runs the larger-board tests
at these two orders. The small-board stage runs once if any argument is
below 34. Any order through 36 invokes the shared tariff checks.
Omit the arguments for the full verification.
The total can take around two hours on a single core. The dominant costs
are enumerating low-priced rows and coloring graphs of possible rows.
Memory use is reduced by reusing the graph for successive queries at one
pivot, then discarding it as the pivot changes.

## Coverage

- `occupancy.py` implements Lemma `five:occupancy`. `tariffs.py` checks the
  hypotheses and sums in `five:quartet`, `five:pair` and `five:six`.
  The last includes auxiliary prices at 37, 38 and 49 even though it runs
  as part of the small-board stage. It supplies the gain estimate used
  by `six:gain6`.
- `patterns.py` and `degree.rs` check the finite parts of `five:105`.
  `quintuples.py` checks the prices, implications, and coverage in the
  order-28 through order-33 part of `five:bound`.
- `palette.py` verifies the labeled partitions of `five:palette` by
  enumerating all eligible tuples on the normalized grid.
- `seven.py` rules out the first loss of a common pair and the last loss
  of a common site both at seven, from 50 through 79. For the other
  possibilities with the pair present through size six use `six:gain6`
  and `six:prefix`.
- `retained.py` rules out a first loss at six, and a loss at five without
  a distinguished intersection. The size-six gains alone suffice
  at orders 34 through 37.
  From 38 on this program checks the remaining subfamily after removing
  quintuples, with the original omitting witnesses still available.
- `middle.py` and `distinguished.py` treat a distinguished intersection
  at five from 34 to 79, targeting B through 36 and B+1 at higher orders.
  The first file has the scalar updates and the second the
  subdivisions, pivot bounds, phase tests, and final graph coloring.
  The initial bin counts and numbers of chart calls printed for each
  order are diagnostics. An assertion checks that no final bin remains.
- `native.py` implements `five:native`, `marks.py` with `marks.rs`
  implements `five:marks`, and `chart.py` with `chart.rs` implements
  `five:chart`. These modules are also used in adjacent sections.
  `runtime.py` provides their persistent local processes.

This directory uses `common` for the grid, block, and Rust launch
routines, `four` and `large` for one-deletion bounds, and `six` for the
integer and coloring tests on a tail, intrinsic prices, rooted weights,
and vacancies. To verify the separate finite propositions cited in
the argument, run the complete package as well. In particular the
upper-order sweeps use the omitter thresholds in `lem:bridge`.
The bound at minimum five uses only the displayed preliminary lemmas
from the sixth-layer section, which themselves use independent
preliminary estimates from this section.

## Integer certificates

The files `rows*.xz` are lists of integer combinations for the first
set of prices. The files `prices*.xz` supply the remaining quintuple
prices. Each file is one XZ stream. The uncompressed bytes encode
nonnegative integers in base 128, low digits first. The high bit marks a
digit followed by another digit of the same integer.

Each record begins with nine integers giving the test type, key, inclusive
left and right pivot limits, three price parameters, common multiplier
scale, and number of inequalities. See `tariffs.py` and `quintuples.py`
for the meaning of each type. The fixed-price tests supply their own
prices. A key is used only where its role is checked. Each inequality
gives a positive multiplier and a kind.

* Kinds 0, 1, and 2 give the left and right lists of variable indices.
  Each list is coded by length and successive differences starting at
  zero. Kind 0 is an implication with constant zero. Kind 1 is a
  conflicting set with bound one. Kind 2 requires at least two owners
  of the indicated support.
* Kind 3 charges the sum of all phase variables against one. Kind 4
  gives a single row index and charges that row against the sum of its
  admissible phase variables.

Each variable list is reconstructed and sorted by integer label. Row
variables are positive site masks, hull activations are negatives of
site masks, and phase variables start at two to the board size. The
checker constructs candidates, weights, admissible activations,
intersections and phase restrictions from the board. It checks every
combination term against those data, reinserts the positive residual
coefficients at their unit upper bounds, and uses exact integer division
only at the final comparison. Coverage is tested separately, including
any use of reflection. No optimality or exhaustiveness of the search
that found the multipliers is assumed.

## Arithmetic bounds

All Python score calculations use unbounded integers. Fractions in the
moment estimates are exact. The Rust calculations have the following
bounds.

* `degree.rs` uses signed 64-bit arithmetic. Degrees are at most 67, the
  degree sum at most 269, and the scaled slopes at most 1225. Each
  squared argument has absolute value below six million before squaring.
  There are ten pairs. Even the sum of the absolute values of the scaled
  terms is below ten quadrillion.
* `marks.rs` uses signed 64-bit arithmetic with at most 200 sites.
  Every rectangle has at most 40000 cells, every endpoint length is at
  most 200, and there are fewer than 40000 signed tag occurrences per
  root. A mean charge multiplied by 10000 is below one billion and is
  applied to at most 40000 brackets per region. All accumulated values
  are below one quadrillion.
* `chart.rs` uses 128-bit site masks with at most 79 sites. The tests
  on slices of the candidate list use 64-bit words, with no shift by a
  full word. Each single residue line contains at most 3160 intervals.
  At most 18 nonunit pitches are used, so the sum of the line maxima
  is below 65536. Query fields stored in 16-bit counts are range-checked
  when prepared and read. All mask index arithmetic fits in a 32-bit
  unsigned integer even on a board with the largest permitted order.

# A site with large omitters and unrestricted short rows

Run `python -I -B -S verify.py --only star` in the supplement root, or
`python -B -S check/star/check.py`. Allow about a minute. This stage
uses Python and Rust with their standard libraries. No stored numerical
answers are read. `thresholds.py` is the piecewise threshold table shared
with the pair and triple arguments.

The proof first uses the saving from the large-omitter lemma
(`bridge` and `infinite`) when the total number of pairs and triples is
small. Its other case uses the graph of actual triples. The required
computations are as follows.

* `angles.py` checks the sieve, the finite sums of coprime pairs, and
  the inequalities for primitive labels. The small test covers
  4,022,870 configurations. The two higher ranges use 288 and 1,600
  as the breakpoints.
* `scale.py` checks all four scaled regimes from order 240 onward.
  It splits at each threshold in the primitive-label estimate and
  recursively bisects a longest side. On every retained box each
  parity case must pass at least one of the two inequalities. There
  are 2,282, 1,537, 1,017 and 1,199 terminal comparisons. Endpoints
  and intermediate values in these bounds use integers and exact
  rational numbers.
* `finite.py` verifies supporting inequalities at orders 15 to 239.
  The first range through 31 is handled by the direct argument in the
  paper. At orders 32 to 239 it bounds the omitter count by size,
  groups the possible missing edge counts, and passes 63,213 groups
  to `finite.rs`. This program regenerates the position tables. Each
  excess above the proposed integral bound, measured in hundredths,
  must be less than 100. The maximum is 84 at order 42.

The Python sources use `common/grids.py`, `large/triples.py` and
`infinite/rates.py` for the supporting bounds, and `common/launch.py`
for execution. The Rust source includes `common/rect.rs`. The integer
tables use signed 64-bit scores and checked arithmetic. The receiver
checks that every order arrives in sequence and the input ends after
the last group. A successful stage ends with `PASS unrestricted star`.

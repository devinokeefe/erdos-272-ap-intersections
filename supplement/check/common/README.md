# Grids, private pairs and reusable operations

From the supplement root run `python -I -B -S verify.py --only common`.
The direct command `python -B -S check/common/check.py` needs only the Python
standard library, with assertions. No input data or external programs are
used by this stage. Allow a few seconds.

## Checks in this stage

* `check.py` tests the bounds for the small orders in *Rows through a
  progression*. It visits all 80 eligible divisor ideals for gaps through
  38 and checks the stated correction inequalities. The exceptional case
  at gap six with ideal {1,2,3} requires the separate argument in the
  paper. It also checks supported pairs, the inversion of the interval
  count and 235 cases with a retained pitch-two or pitch-three progression.
* `root.py` checks the weighted inequality for deficient exterior pairs
  in *What a crooked row through one site costs*. The row starts at the
  root and one neighbour. An extension adjoins a whole hull, normalizes
  by the gcd and identifies reflections. At sizes 5 through 9 one gets
  13, 45, 172, 673 and 2,759 connected shapes. The separate loop over
  one-sided extensions uses the proved totient cutoff. Each potential
  deficiency is tested directly on its integer hull. All weights are
  integers, except that the sum of ratios for size nine is tested as
  a reduced fraction.

## Operations used by other stages

The other drivers call these functions on their own parameters. Running
`common` alone does not check those applications.

* `grids.py` generates divisor ideals by adjoining an element only when
  all its proper divisors are present. `boundary` lists the minimal missing
  divisors. `cover` first pays all forced vertices, then branches on each
  endpoint of an uncovered edge. `base`, `reserved` and `correction` implement
  the bounds with and without a reserved row. `sites` gives a bit mask of
  occupied internal positions. `support` and `rough` implement the ordinary
  support and the coarser prime-factor estimates.
* `blocks.py` implements the two-list bounds in the section on contact
  charges. In `side_table` the state records how many targets may still be
  chosen and which nearer gaps are forbidden. Dropping restrictions on
  the omitted tail of the sorted list gives an upper bound. `block` returns
  the bound and the width for a joint saving. `saving` applies both tests
  for the total saving across a list of blocks.
* `dual.py` checks the last, arithmetic step of an integer linear combination
  for variables between zero and one. The caller checks the meaning of
  every rule and the domain it covers. The numerator of each positive
  residual coefficient is charged at full value.
* `rect.rs` counts points of a rectangle above a diagonal by subtracting
  triangular numbers, with nonpositive arguments giving zero.
* `launch.py` compiles Rust files in temporary directories with overflow
  checks, starts scripts with assertions available, and supports explicit
  end-of-stream and return-code checks for persistent workers.

Python integers and exact floor division are used throughout the discrete
bounds. Integer square roots are rounded down. Memoization changes only
the amount of work.

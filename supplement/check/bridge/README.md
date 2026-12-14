# Finite bounds at one site

Run `python -I -B -S verify.py --only bridge` from the supplement root.
Alternatively run `python -B -S check/bridge/check.py` with `rustc` on
the path. Allow about a minute. This check requires no certificates.

This is the finite part of *A site with large omitters*. Every member
has at least four sites. The variable being partitioned is the size of
the shortest omitter of a particular site, from the applicable lower
threshold through the order minus one. The complementary analytic
estimate from order 676 is checked in `infinite`.

* `check.rs` includes the other three Rust sources. `base.rs` uses
  `../common/rect.rs` and supplies the contact, primitive pair and
  intrinsic triple counts, including the debit for one deletion.
* `middle.rs` starts at order 152 and covers consecutive groups through
  675. A range uses the smaller target and the larger available board.
  The procedure shortens an unsuccessful group and requires success
  even if the group is reduced to one order. Within each group it
  advances only to the next uncovered omitter size.
* `fine.rs` checks orders 15 through 151. It first tries a coarse bound.
  Where necessary it keeps the common point of the spans and the
  ordinary interval positions, testing both parity choices. The routine
  `solve` uses the strongest successful price for each state. The least
  of the resulting allowances must cover the left endpoint of the
  current omitter range. Monotonicity of the contact count determines
  the last size covered. The 219 tests include the four separate
  bounds with saving four on orders 24 to 27. The reference counts
  are 510 size ranges and 22,977 detailed pivot tests.

All scores use signed 64-bit arithmetic. The board used for the tables
has order at most 676. Factor and count tables use nonnegative indices.
Where bounds are divided, the code either uses nonnegative quantities,
uses Euclidean division, or checks the sign before turning a budget into
an admissible range. The Python driver uses `common/launch.py` and checks
the return code. The final line from the binary is `PASS finite bridge`.

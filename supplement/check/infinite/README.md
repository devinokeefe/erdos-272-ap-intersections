# Uniform estimates and the transition to the infinite range

Run `python -I -B -S verify.py --only infinite` at the supplement root,
or `python -B -S check/infinite/check.py`. This stage uses only Python
with its standard library. Allow several minutes. It covers the finite
inequalities in *The infinite range*, including the last line of the
preceding large-omitter lemma. All analytic comparisons extending the
tests to whole ranges are proved in the paper.

1. `omitter.py` verifies the rational bounds involving primes,
   progressions, logarithms and rounding. It checks the two endpoint
   comparisons in the small regime and covers the remaining rectangle
   by 23,520 boxes of width 1/224 in the large regime. The latter
   maximum occurs at lower corner (1/224,64/224).
2. `scaled.py` covers the short-omitter case from order 14,400.
   It enumerates the permitted prime exponents for the five-unit charge
   and takes account of the tail bound. The correction ratio is 7/576.
   There are 162 choices of the scaled prefix index and 257 choices of
   the ordinary-count index. The maximum occurs at (80,216).
3. `short.py` covers the short-omitter case on orders 1,000 through
   14,399. The 167 entries in `bands.txt` are proposed right endpoints,
   in increasing order. No value of a bound is supplied. The next
   group starts one above the previous endpoint, and the last one
   must end at 14,399. Each group uses the larger board and the
   smaller target. Every admissible prefix index is tested. Every
   interval of ordinary counts starts at the first number not yet
   covered and must advance by at least one. This gives 31,669 intervals
   and 97,132 calls to the near-progression estimate.

`rates.py` supplies the intrinsic triple bounds. `short.py` imports
the stock and near-progression counts from `large/profiles.py` and
`large/near.py`. Those calls use shared Python routines, including
`common/grids.py`. They do not use the certificates for the finite range
in `large`. `common/launch.py` runs the three scripts separately.

All comparisons use integers or reduced fractions. Roots are bounded
with integer square roots and logarithms with partial exponential
series and the stated analytic inequalities. A complete run ends
with `PASS infinite ranges`.

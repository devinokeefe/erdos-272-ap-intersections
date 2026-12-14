# Rooted estimate and orders 1 to 12

Run `python -B -S check/initial/check.py` from the supplement root. Standard Python 3.10 or later suffices. The checker reads no files. Time is on the order of seconds.

* `rooted` checks the rational prime sum and all 1,275 integer rectangles in the common-point lemma. All larger rectangles are covered by the estimate in the paper.
* `signs` generates progressions from the definition, then visits every nonempty mask of length 12 and checks the diagonal signs through size eight. Smaller boards embed by appending zero bits.
* `board` and `exclude` implement the two finite clique tests from the section on the first twelve orders. The graphs are built directly. The vertex order uses the number of legal intersections, breaking ties by larger mask. Greedy coloring provides an upper bound, and branching handles every color that could contain the last member of a clique. The check counts are printed to facilitate comparison with a fresh implementation. No expected call count is used as a proof.

Every calculation uses arbitrary-precision integers or reduced rational numbers. The board verifier presupposes the analytic arguments in the manuscript. A zero exit status means all required checks passed.

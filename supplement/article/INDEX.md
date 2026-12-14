# Verification by section

*A sharp bound for families with arithmetic progression intersections*  
Devin O’Keefe · Version 1 · 14 December 2026

Look up a section number or a result below. The tables identify the
source files for individual calculations. The names shown are
relative to the supplement’s `check/` directory. Parentheses
identify a routine, an input or the orders where the calculation applies.
The [input tables](#compressed-inputs) list the certificates and parameter
partitions by order.

The [replay instructions](../README.md) explain how to run the thirteen
stages and link to their separate guides. A stage may use code from
several directories. The [proof guide](../PROOF.md) records the logical
dependencies. A single calculation checks only its part of the proof.

To inspect §12.3, run `python -B -S check/teen/example.py` from the
supplement root. The last line should be

```text
Worked chart at 13 sites 250 914 18578 18592
```

The four numbers after the order count non-AP triples, count candidates
of positive gain, and give the two sides of the final strict inequality
for pivot 6. The other pivots are checked in the full run.

## Counting and the common-point bound

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §2.4 | Families through one point · Lemma 2.3 | [`initial/check.py`](../check/initial/check.py) (`rooted`) |
| §4.4 | Savings from ordinary intervals · Corollary 4.6 | [`common/check.py`](../check/common/check.py) (`small`) |
| §5.2 | The two-list bound | [`common/blocks.py`](../check/common/blocks.py) (`side_table`, `side`, `star`, `ordering`) |
| §6 | Private triples through a fixed site · Lemma 6.2 | [`common/root.py`](../check/common/root.py) (`check`) |
| §7 | Private triples and deletion distance · Proposition 7.1 | [`four/tariff.py`](../check/four/tariff.py) (`check`, `sieve`), [`four/tariff.rs`](../check/four/tariff.rs) |
| §8.1 | Where labels occur | [`four/labels.py`](../check/four/labels.py) (`thresholds`, `midpoint`, `grid`) |
| §8.4 | Coupling the excesses · Proposition 8.1 | [`four/labels.py`](../check/four/labels.py) (`upper`, `excess`) |
| §8.5 | A joint bound from missing ordinary intervals | [`large/labels.py`](../check/large/labels.py) (`upper`, `corners`, `occupied`), [`large/corners.rs`](../check/large/corners.rs) |

## Large omitters

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §9.3 | Orders 152–675 | [`bridge/middle.rs`](../check/bridge/middle.rs) |
| §9.4 | Orders 15–151 | [`bridge/fine.rs`](../check/bridge/fine.rs) |
| §10.2 | A site with no small omitter at orders 676 and above | [`infinite/omitter.py`](../check/infinite/omitter.py) |
| §10.3 | Small omitters and the number of deletions | [`infinite/rates.py`](../check/infinite/rates.py) |
| §10.4 | Orders 1000–14,399 | [`infinite/short.py`](../check/infinite/short.py), [`infinite/bands.txt`](../check/infinite/bands.txt) (group endpoints) |
| §10.5 | A uniform bound from 14,400 onward | [`infinite/scaled.py`](../check/infinite/scaled.py) |
| §11.3 | When there are no nonunit genuine omitters | [`star/finite.py`](../check/star/finite.py) |
| §11.4 | Comparison of the bounds at orders 32–239 | [`star/finite.py`](../check/star/finite.py), [`star/finite.rs`](../check/star/finite.rs) |
| §11.5 | The cost of a prescribed right endpoint | [`star/angles.py`](../check/star/angles.py) |
| §11.6 | Two bounds for the excess at large orders | [`star/scale.py`](../check/star/scale.py) |

## Certificates, small orders and repeated triples

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §12.1 | Weighted inequalities | [`teen/charts.py`](../check/teen/charts.py) (`verify`), [`common/dual.py`](../check/common/dual.py) |
| §12.3 | An example on thirteen sites | [`teen/L13.xz`](../check/teen/L13.xz) (pivot 6), [`teen/example.py`](../check/teen/example.py) (`example`) |
| §12.5 | Coloring at a fixed position | [`four/graph.rs`](../check/four/graph.rs) |
| §13 | Orders 1–12 · Proposition 13.1 | [`initial/check.py`](../check/initial/check.py) (`signs`, `board`) |
| §14.1 | Several pairs at orders 13–27 | [`pairs/star.rs`](../check/pairs/star.rs) |
| §14.2 | Three short witnesses | [`pairs/two.rs`](../check/pairs/two.rs) |
| §14.3 | Geometry at two sites | [`pairs/long.py`](../check/pairs/long.py) |
| §14.4 | Empty intersection of the short rows | [`pairs/empty.rs`](../check/pairs/empty.rs), [`pairs/direct.rs`](../check/pairs/direct.rs) |
| §14.5 | Both endpoints common to the short rows | [`pairs/long.py`](../check/pairs/long.py), [`pairs/both.rs`](../check/pairs/both.rs) (`profile`, `arms`), [`common/check.py`](../check/common/check.py), [`pairs/early.py`](../check/pairs/early.py) |
| §14.6 | One common endpoint | [`pairs/one.rs`](../check/pairs/one.rs) |
| §15.1 | Three triples without a common point · Lemma 15.2 | [`teen/center.rs`](../check/teen/center.rs), [`teen/terminal.rs`](../check/teen/terminal.rs) |
| §15.2 | Pricing a graph of triples | [`teen/charts.py`](../check/teen/charts.py) |
| §15.3 | Crooked rows through a fixed progression | [`teen/charts.py`](../check/teen/charts.py) |
| §15.4 | Adjacent edges | [`teen/charts.py`](../check/teen/charts.py) |
| §15.5 | Rows of size at least four · Proposition 15.1 | [`teen/charts.py`](../check/teen/charts.py) |
| §16.1 | A subfamily with no repeated triple · Lemma 16.3 | [`twenties/matching.py`](../check/twenties/matching.py) |
| §16.1 | A subfamily with no repeated triple · Lemmas 16.4 and 16.5 | [`twenties/repeat.py`](../check/twenties/repeat.py) |
| §16.2 | Two prescribed repetitions · Proposition 16.1 | [`teen/twins.py`](../check/teen/twins.py) (through 19), [`twenties/double.py`](../check/twenties/double.py) (order 20) |

## Five-element rows and orders 20–27

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §17.1 | Charging for occupied hulls | [`five/occupancy.py`](../check/five/occupancy.py) |
| §17.1 | Charging for occupied hulls · Lemma 17.3 | [`five/tariffs.py`](../check/five/tariffs.py) |
| §17.2 | Weighted intersections at orders 20–27 · Lemmas 17.4 and 17.5 | [`five/tariffs.py`](../check/five/tariffs.py) |
| §17.3 | Quintuples on up to 36 sites · Lemma 17.7 | [`five/patterns.py`](../check/five/patterns.py), [`five/degree.rs`](../check/five/degree.rs) |
| §17.3.1 | Prices for the quintuples | [`five/quintuples.py`](../check/five/quintuples.py) |
| §17.5 | A pair common to the short rows · Lemma 17.9 | [`five/palette.py`](../check/five/palette.py) |
| §17.6 | Two estimates for the outer strips · Lemma 17.10 | [`five/marks.rs`](../check/five/marks.rs), [`five/marks.py`](../check/five/marks.py) |
| §17.7 | Restrictions from a nonunit pitch · Lemma 17.11 | [`five/native.py`](../check/five/native.py) (`pitch`) |
| §17.8 | Coloring one-deletion members | [`five/chart.rs`](../check/five/chart.rs) |
| §17.9 | When the common pair persists through size six | [`five/seven.py`](../check/five/seven.py) |
| §17.10 | Setting aside the five-site members | [`five/retained.py`](../check/five/retained.py), [`six/bands.py`](../check/six/bands.py), [`six/narrow.py`](../check/six/narrow.py) |
| §17.11 | A distinguished intersection of quintuples | [`five/middle.py`](../check/five/middle.py) (`stars`, `heavy`) |
| §17.13 | Exhausting the distinguished case | [`five/middle.py`](../check/five/middle.py), [`five/distinguished.py`](../check/five/distinguished.py) |
| §18.1 | Rows of positive gain | [`twenties/prices.py`](../check/twenties/prices.py), [`twenties/board.py`](../check/twenties/board.py) |
| §18.2 | Charging omissions of a support | [`twenties/support.py`](../check/twenties/support.py) |
| §18.2 | Charging omissions of a support · Lemma 18.2 | [`twenties/repeat.py`](../check/twenties/repeat.py) |
| §18.3 | Repeated triples among quartets | [`twenties/support.py`](../check/twenties/support.py) |
| §18.3.1 | Repetitions meeting in one site | [`twenties/double.py`](../check/twenties/double.py), [`twenties/contacts.py`](../check/twenties/contacts.py), [`twenties/occupy.py`](../check/twenties/occupy.py) |
| §18.4 | A common pair and one prescribed triple | [`twenties/cover.py`](../check/twenties/cover.py), [`four/graph.rs`](../check/four/graph.rs) |
| §18.5 | The graph of the triples | [`twenties/light.py`](../check/twenties/light.py) |

## Families containing a triple

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §19.1.2 | Exterior pairs and genuine members | [`three/links.rs`](../check/three/links.rs) |
| §19.1.3 | Orders 28–239 | [`three/links.rs`](../check/three/links.rs) (`weighed`) |
| §19.1.4 | Orders 13–27 · Lemmas 19.6 and 19.7 | [`three/links.rs`](../check/three/links.rs), [`three/check.py`](../check/three/check.py) |
| §19.3 | No common site in the triples | [`three/empty.rs`](../check/three/empty.rs), [`three/check.py`](../check/three/check.py) (`empty`) (equation T2 at orders 74–999) |
| §19.4.2 | Combining the counts · Lemma 19.9 | [`three/ranges.py`](../check/three/ranges.py) |
| §19.5 | An allowance for short rows on a pair · Lemma 19.10 | [`three/prefix.py`](../check/three/prefix.py) |
| §19.6 | Contact assignments below 106 sites | [`three/prefix.py`](../check/three/prefix.py), [`three/positions.py`](../check/three/positions.py) (`six`), [`six/bands.py`](../check/six/bands.py) |
| §19.6.1 | Fixing the root and pivot | [`three/positions.py`](../check/three/positions.py), [`three/geometry.rs`](../check/three/geometry.rs), [`large/labels.py`](../check/large/labels.py) |
| §19.6.2 | Testing individual deletions | [`three/marked.rs`](../check/three/marked.rs) |
| §19.6.3 | At most three stars | [`four/contacts.py`](../check/four/contacts.py), [`three/positions.py`](../check/three/positions.py), [`four/meter.py`](../check/four/meter.py) (`grid`) |
| §19.6.4 | Several triples through one pair at small orders · Lemma 19.11 | [`three/check.py`](../check/three/check.py) (`short_books`) |

## Orders 37–79 with minimum size at least six

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §20.1 | Enumerating sets with few intrinsic triples | [`six/shapes.rs`](../check/six/shapes.rs) |
| §20.2 | A common pair through size six · Lemma 20.1 | [`six/prices.py`](../check/six/prices.py) |
| §20.3 | Charges through a site · Lemma 20.2 | [`six/root.rs`](../check/six/root.rs) |
| §20.4 | Vacancies under ordinary intervals · Lemma 20.3 | [`six/holes.py`](../check/six/holes.py) (`raw`) |
| §20.5 | A price for genuine rows on each residue line | [`six/prices.py`](../check/six/prices.py) (`extra`), [`six/color.rs`](../check/six/color.rs) |
| §20.5 | A price for genuine rows on each residue line · Lemma 20.4 | [`six/pitch.rs`](../check/six/pitch.rs) |
| §20.6 | Removing a short prefix and using its witnesses | [`large/labels.py`](../check/large/labels.py), [`six/raises.py`](../check/six/raises.py) (six vectors), [`six/bands.py`](../check/six/bands.py) |
| §20.6 | Removing a short prefix and using its witnesses · Proposition 20.5 | [`six/prefix.py`](../check/six/prefix.py), [`six/coverage.py`](../check/six/coverage.py) (`short`) |
| §20.7 | Labels and missing intervals on three residue lines · Lemma 20.6 | [`six/area.py`](../check/six/area.py) (`top`, `refine`), [`six/area.rs`](../check/six/area.rs) (`need`) |
| §20.8 | Intersections of rows of equal size · Lemma 20.8 | [`six/coverage.py`](../check/six/coverage.py) (`upper`) |
| §20.9 | The last cases at minimum six · Lemma 20.9 | [`six/seven.py`](../check/six/seven.py) (`locate`) |
| §20.9 | The last cases at minimum six | [`six/located.rs`](../check/six/located.rs), [`six/coverage.py`](../check/six/coverage.py) (`tall`), [`six/narrow.py`](../check/six/narrow.py) |

## Minimum size four and the remaining orders below 1,000

| Section | Argument | Source or input |
| :--- | :--- | :--- |
| §21.2 | Bounds from the first contacts | [`four/contacts.py`](../check/four/contacts.py) (`small_prices`), [`four/tiny.py`](../check/four/tiny.py), [`four/geometry.py`](../check/four/geometry.py) |
| §21.3 | Restrictions on the counts | [`four/geometry.py`](../check/four/geometry.py) |
| §21.4 | An additional bound for the quartets in V | [`four/quad.rs`](../check/four/quad.rs) |
| §21.5 | Combining the bounds for minimum size four | [`four/check.py`](../check/four/check.py), [`four/meter.py`](../check/four/meter.py), [`four/placements.py`](../check/four/placements.py) |
| §22.2 | Sharing the one-deletion correction | [`large/triples.py`](../check/large/triples.py) |
| §22.3 | Combining the exceptions at deletion distances one and two | [`large/two.py`](../check/large/two.py) |
| §22.4 | A bound from the ordinary interval diagram | [`large/pivot.rs`](../check/large/pivot.rs) |
| §22.5 | Several deletions | [`large/near.py`](../check/large/near.py) |
| §22.6 | Counting intervals on a residue line | [`large/centers.rs`](../check/large/centers.rs) |
| §22.7 | A common site in the short rows | [`large/root.rs`](../check/large/root.rs), [`large/sites.rs`](../check/large/sites.rs) |
| §22.8 | Combining the bounds for orders 80–999 | [`large/profiles.py`](../check/large/profiles.py) (`ordinary_max`, `nonunit_max`, `easy`), [`large/bounds.py`](../check/large/bounds.py), [`large/tight.py`](../check/large/tight.py) |
| §22.8 | Combining the bounds for orders 80–999 · Proposition 22.1 | [`large/check.py`](../check/large/check.py) |

## Compressed inputs

Each link in the last column selects a file by order or order range.
Files shared by several arguments appear once here. See [the data inventory](../DATA.tsv) for sizes and record counts. Each stage guide
describes its encoding.

### Thirteen to nineteen sites

See the [stage guide](../check/teen/README.md).

| Paper | Calculation | Input by order |
| :--- | :--- | :--- |
| 15.2 | D. Two small omitters of the common site | [13](../check/teen/D13.xz), [14](../check/teen/D14.xz), [15](../check/teen/D15.xz), [16](../check/teen/D16.xz), [17](../check/teen/D17.xz), [18](../check/teen/D18.xz), [19](../check/teen/D19.xz) |
| 15.2 | M. The triple graph is a matching | [13](../check/teen/M13.xz), [14](../check/teen/M14.xz), [15](../check/teen/M15.xz), [16](../check/teen/M16.xz), [17](../check/teen/M17.xz), [18](../check/teen/M18.xz), [19](../check/teen/M19.xz) |
| 15.3–15.4 | B. At least two triples share a pair common to all triples | [13](../check/teen/B13.xz), [14](../check/teen/B14.xz), [15](../check/teen/B15.xz), [16](../check/teen/B16.xz), [17](../check/teen/B17.xz), [18](../check/teen/B18.xz), [19](../check/teen/B19.xz) |
| 15.3–15.4 | G. Adjacent edges with no vertex common to every edge | [13](../check/teen/G13.xz), [14](../check/teen/G14.xz), [15](../check/teen/G15.xz), [16](../check/teen/G16.xz), [17](../check/teen/G17.xz), [18](../check/teen/G18.xz), [19](../check/teen/G19.xz) |
| 12.3, 15.5 | L. Minimum size at least four. The example uses order 13 | [13](../check/teen/L13.xz), [14](../check/teen/L14.xz) |
| 15.5 | Q. Lower bound on the number of quartets | [15](../check/teen/Q15.xz), [16](../check/teen/Q16.xz), [17](../check/teen/Q17.xz), [18](../check/teen/Q18.xz), [19](../check/teen/Q19.xz) |
| 15.5 | W. Lower bounds on short omitters at each site | [15](../check/teen/W15.xz), [16](../check/teen/W16.xz), [17](../check/teen/W17.xz), [18](../check/teen/W18.xz), [19](../check/teen/W19.xz) |
| 16.2 | Two repeated triples meeting in one site | [15](../check/teen/DUO15.xz), [16](../check/teen/DUO16.xz), [17](../check/teen/DUO17.xz), [18](../check/teen/DUO18.xz), [19](../check/teen/DUO19.xz) |

### Five-element rows and related estimates

See the [stage guide](../check/five/README.md).

| Paper | Calculation | Input by order |
| :--- | :--- | :--- |
| 17.2 | Weighted quartet bound | [20](../check/five/rows20.xz), [21](../check/five/rows21.xz), [22](../check/five/rows22.xz), [23](../check/five/rows23.xz) |
| 17.2 | Occupancy and weighted intersections | [24](../check/five/rows24.xz), [25](../check/five/rows25.xz), [26](../check/five/rows26.xz), [27](../check/five/rows27.xz) |
| 17.1 | Occupancy from size six | [28](../check/five/rows28.xz), [29](../check/five/rows29.xz), [30](../check/five/rows30.xz), [31](../check/five/rows31.xz), [32](../check/five/rows32.xz), [33](../check/five/rows33.xz), [34](../check/five/rows34.xz), [35](../check/five/rows35.xz), [36](../check/five/rows36.xz), [37](../check/five/rows37.xz), [38](../check/five/rows38.xz) |
| 17.1, 20.2 | Rows of size at least seven at deletion distance at most one | [49](../check/five/rows49.xz) |
| 17.3.1 | Quintuples and repeated four-term progressions | [28](../check/five/prices28.xz), [29](../check/five/prices29.xz), [30](../check/five/prices30.xz), [31](../check/five/prices31.xz), [32](../check/five/prices32.xz), [33](../check/five/prices33.xz) |

The common-pair conclusion holds at orders 20–26. With no quartets
the stronger bound holds at 20–27. Orders 28–38 also enter
later estimates in §§17.10, 19.5, 20.2 and 21.1 where applicable.
For the size-seven estimate at orders 37–49 the calculation on 49
sites applies by embedding.

### Repeated triples and orders 20–27

See the [stage guide](../check/twenties/README.md).

| Paper | Calculation | Input by order |
| :--- | :--- | :--- |
| 16.2, 18.3.1 | Two repeated triples, with the refinement in §18.3.1 at 21–23 | [20](../check/twenties/data/double20-0.xz), [21](../check/twenties/data/double21-0.xz), [22](../check/twenties/data/double22-0.xz), [23](../check/twenties/data/double23-0.xz) |
| 18.3, 18.5 | Omission of a site | [20](../check/twenties/data/price20-0.xz), [21](../check/twenties/data/price21-0.xz), [22](../check/twenties/data/price22-0.xz) |
| 18.2–18.5 | Omissions of a site, pair or triple. The order 23 file also includes the unrooted quartet bound | [21](../check/twenties/data/supports21-0.xz), [22](../check/twenties/data/supports22-0.xz), [23](../check/twenties/data/supports23-0.xz), [24](../check/twenties/data/supports24-0.xz), [25](../check/twenties/data/supports25-0.xz), [26](../check/twenties/data/supports26-0.xz), [27](../check/twenties/data/supports27-0.xz) |

### Orders 80–999

See the [stage guide](../check/large/README.md).

| Paper | Calculation | Input by order |
| :--- | :--- | :--- |
| 22.8 | Parameter partitions and bounds (`lower`) | [80–102](../check/large/lower.xz) |
| 22.8 | Parameter partitions and bounds (`inner`) | [103–151](../check/large/inner.xz) |
| 22.8 | Parameter partitions and bounds (`nearby`) | [152–200](../check/large/nearby.xz) |
| 22.8 | Parameter partitions and bounds (`middle`) | [201–249](../check/large/middle.xz) |
| 22.8 | Parameter partitions and bounds (`center`) | [250–349](../check/large/center.xz) |
| 22.8 | Parameter partitions and bounds (`west`) | [350–479](../check/large/west.xz) |
| 22.8 | Parameter partitions and bounds (`east`) | [480–999](../check/large/east.xz) |

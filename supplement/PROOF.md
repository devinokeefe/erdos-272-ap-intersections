# Reading order and logical dependencies

This is an index of the proof in [the article](article/main.tex).
Read a row after its inputs. A stage in the fourth column identifies
local computations. A dash means the block only uses text or previous
bounds. Stages may be executed in any order. Some are used by more
than one block.

The first table suppresses an input already required by another
input in the same row. The complete list of direct references and
additional inputs follows. These inputs include mathematical uses and
cross-references, including some expository ones. Source modules
shared by two verifiers do not by themselves give logical dependence.
The division into blocks is conservative. A reference to a local
lemma can order a whole chapter before the chapter citing it.

| Block | Argument | Read after | Local computation | TeX label |
| --- | --- | --- | --- | --- |
| Basics | Construction, windows, privacy and common point | — | [initial](check/initial/README.md) | `lem:common` |
| Grids | Rows through a progression | Basics | [common](check/common/README.md) | `lem:grid` |
| Prices | First contacts and two lists | Grids | [common](check/common/README.md) | `lem:blocks` |
| Roots | Rooted costs and enclosure | Basics | [common](check/common/README.md) | `lem:rates` |
| Tariff | Intrinsic triples | Basics | [four](check/four/README.md) | `four:tariff` |
| Labels | Deletion of one site | Basics | [four](check/four/README.md), [large](check/large/README.md) | `labels:bound` |
| Charts | Integer combinations and row generation | Basics | — | `eq:dual` |
| Color | Coloring at a pivot, including minimum three | Basics | [four](check/four/README.md) | `four:colors` |
| Start | All orders through twelve | Basics | [initial](check/initial/README.md) | `initial:bound` |
| FifthTools | General prices, occupancy and catalogues | Prices, Tariff, Charts | [five](check/five/README.md) | `five:six` |
| LargeTools | Occupied triples, pivots and several deletions | Roots, Labels, FifthTools | [large](check/large/README.md) | `large:near` |
| Height | A large shortest omitter and the infinite range | LargeTools | [bridge](check/bridge/README.md), [infinite](check/infinite/README.md) | `lem:bridge` |
| Star | A large shortest omitter with short members allowed | Height | [star](check/star/README.md) | `lem:star` |
| Sixth | Prefixes and minimum at least six | Height | [six](check/six/README.md) | `six:bound` |
| Fifth | Minimum at least five through 36, minimum five to 79 | Sixth | [five](check/five/README.md) | `five:bound` |
| Fourth | Minimum four and lower-order auxiliary tests | Color, Fifth | [four](check/four/README.md) | `four:bound` |
| Large | Minimum at least four at 80 to 999 | Fifth | [large](check/large/README.md) | `large:bound` |
| Multiple | Several actual pairs and witnesses at 13 to 27 | Grids, Charts, Start | [pairs](check/pairs/README.md) | `pairs:multiple` |
| Center | One-site counts, unconditional conclusion from 52 | Star | [three](check/three/README.md) | `three:center` |
| Exclusive | One exclusive triple with a unique pair at 13 to 27 | Color, Multiple, Center | [three](check/three/README.md) | `three:shortpair` |
| Pairs | Two-site transversal, all orders | Exclusive | [pairs](check/pairs/README.md) | `pairs:bound` |
| AfterPairs | Links without a pair at 20 to 27 and center at 28 to 51 | Pairs | [three](check/three/README.md) | `three:shortlinks` |
| Triples | A triple from 28 and the common-pair estimates | Fourth, AfterPairs | [three](check/three/README.md) | `three:bound` |
| Repeat | Two repeated triples and the short-order criterion | Charts | [teen](check/teen/README.md), [twenties](check/twenties/README.md) | `repeat:bound` |
| Teen | Minimum at least three at 13 to 19 | Pairs, Repeat | [teen](check/teen/README.md) | `teen:bound` |
| Middle | Minimum at least three at 20 to 27 | Triples, Teen | [twenties](check/twenties/README.md) | `twenties:bound` |
| Conclusion | Maximum at every positive order | Large, Middle | — | `thm:main` |
| Stability | Further results on families with no common point | Conclusion | — | `thm:stability` |

## Three points to check when reading

1. Replacement in `lem:replace` is conditional. Before using its
   two-omitter conclusion one must establish the transversal-pair
   theorem at that order. The multiple-pair subcase is established
   first. The one-exclusive-triple test can then use that subcase.
2. In [the link calculation](article/three/links.tex), the estimate
   `three:center` is unconditional from 52. The applications before the
   pair theorem at smaller orders use only the counting rules or
   the dedicated estimate `three:shortpair`. The conclusion of
   `three:center` at 28 to 51 and the no-pair version at 20 to 27
   belong to AfterPairs.
3. The estimates for occupied triples, interval prices, coloring
   and rows close to progressions precede their applications to
   whole order ranges. In particular, using `large:near` in the
   infinite range does not require the conclusion `large:bound`.
   The estimates at a prefix starting at size six use auxiliary
   counts from the fifth-size argument. The proposition on size
   five can then use the prefix result.

## Full block inputs

These include the explicit inputs in the plan and those inferred
from the printed references. Within a block and in the mixed
arguments above, the scope and validity of each use must be checked
by a reader. No script proves the implications in the text.

* **Basics** — —
* **Grids** — Basics
* **Prices** — Basics, Grids
* **Roots** — Basics
* **Tariff** — Basics
* **Labels** — Basics
* **Charts** — Basics
* **Color** — Basics
* **Start** — Basics
* **FifthTools** — Basics, Grids, Prices, Tariff, Charts
* **LargeTools** — Basics, Grids, Roots, Tariff, Labels, FifthTools
* **Height** — Basics, Grids, Prices, Roots, Tariff, LargeTools
* **Star** — Basics, Grids, Roots, Tariff, LargeTools, Height
* **Sixth** — Basics, Grids, Prices, Labels, FifthTools, Height
* **Fifth** — Basics, Grids, Prices, Labels, FifthTools, Height, Sixth
* **Fourth** — Basics, Grids, Prices, Tariff, Labels, Color, FifthTools, LargeTools, Height, Sixth, Fifth
* **Large** — Basics, Grids, Prices, Roots, Tariff, Labels, FifthTools, LargeTools, Height, Sixth, Fifth
* **Multiple** — Grids, Charts, Start
* **Center** — Basics, Grids, Prices, Roots, Star
* **Exclusive** — Basics, Color, Multiple, Center
* **Pairs** — Basics, Grids, Prices, Roots, Color, Start, Star, Multiple, Center, Exclusive
* **AfterPairs** — Center, Pairs
* **Triples** — Basics, Grids, Prices, Roots, Tariff, Labels, Color, FifthTools, LargeTools, Height, Sixth, Fifth, Fourth, Center, Pairs, AfterPairs
* **Repeat** — Basics, Charts
* **Teen** — Basics, Grids, Charts, Pairs, Repeat
* **Middle** — Basics, Charts, Color, FifthTools, Height, Fifth, Fourth, Pairs, AfterPairs, Triples, Repeat, Teen
* **Conclusion** — Basics, Grids, Prices, Roots, Tariff, Labels, Charts, Start, Height, Star, Sixth, Fifth, Fourth, Large, Center, Exclusive, Pairs, Triples, Repeat, Teen, Middle
* **Stability** — Basics, Grids, Roots, Height, Star, Pairs, Conclusion

## Compressed inputs

The per-file [inventory](DATA.tsv) lists both sizes in bytes.
In the first three groups a record is a certificate and a term is
one listed inequality with its multiplier. In the last group a
record is an inclusive order interval with a proof tree. Its last
column counts combinations used for direct or conditional bounds.

| Directory | Files | Bytes | Records | Terms or combinations |
| --- | ---: | ---: | ---: | ---: |
| teen | 45 | 13,465,156 | 5,804 | 2,491,294 |
| twenties | 14 | 28,431,060 | 4,882 | 4,068,801 |
| five | 26 | 26,231,100 | 648 | 2,366,187 |
| large | 7 | 2,642,972 | 323 | 357,168 |

See the [replay instructions](README.md) for the arithmetic checks.
The order, table entries, references and file inventory are checked
with `review.py`. The second parser in `inventory.py` reads the four
formats independently of the mathematical code.

# Research timeline

This retrospective account explains the dates in footnote 2 of the
[preprint](https://doi.org/10.5281/zenodo.25211062). All times are UTC.
Dates before the Zenodo deposit come from the author's notes and local
files. They document private work and do not establish public priority.

## Development in December 2026

**9–12 December.** The working proof separated families with a common
point, a two-element member, a three-element member and minimum size at
least four. The last case, especially families for which no two points
meet every member, remained open in the 12 December notes.

**13 December.** The author arrived at a candidate argument for all
positive orders. The last calculations concerned families whose smallest
members have size five. By 23:35 the primary runs for orders 37–42 had
all finished. At midnight the comparison runs for orders 37 and 41
were still outstanding. Checks of the reductions and enumeration continued
on 14 December.

**14 December, 00:06–00:08.** The alternate runs for
[41](development/41-alternate.txt) and [37](development/37-alternate.txt)
finished. The [combined record](development/comparison.txt) reports
agreement on 720 placements. The table below gives the scope of that test.

**14 December, 13:47–16:09.** The earlier proof package was assembled.
All thirteen stages finished on Windows and on Ubuntu under WSL.
The [run records](README.md) explain what changed before publication.

**14 December, 20:25.** The final build produced the 175-page preprint
and checked the supplement's manifest, case table and references.

## Public record

On **14 December 2026** [Zenodo](https://zenodo.org/records/25211062)
recorded version 1 at 20:41:33. [DataCite](https://api.datacite.org/dois/10.5281/zenodo.25211062)
registered its DOI at 20:41:40. Anonymous downloads of the paper and
supplement matched the [archived digests](../ZENODO-SHA256SUMS).
A [two-stage run](runs/v1-short-windows.txt) of the public ZIP followed
at 20:53.

## What the development runs compared

In this part of the argument the five-element members share exactly
one point, and two of them also meet elsewhere. Each placement fixes
an integer in the common intersection of the members' real spans, up
to reflection, and one of six residue classes. The tested levels are
possible sizes of the smallest member missing the shared point.

| Order | Levels | Placements | Calls per implementation | Logs |
| ---: | --- | ---: | ---: | --- |
| 37 | 6, 7, 8 | 114 | 50,713 | [Primary](development/37-primary.txt) · [Alternate](development/37-alternate.txt) |
| 38 | 6, 7, 8 | 114 | 35,446 | [Primary](development/38-primary.txt) · [Alternate](development/38-alternate.txt) |
| 39 | 6, 7, 8 | 120 | 41,208 | [Primary](development/39-primary.txt) · [Alternate](development/39-alternate.txt) |
| 40 | 7, 8 | 120 | 26,632 | [Primary](development/40-primary.txt) · [Alternate](development/40-alternate.txt) |
| 41 | 6, 7, 8, 9 | 126 | 39,075 | [Primary](development/41-primary.txt) · [Alternate](development/41-alternate.txt) |
| 42 | 8 | 126 | 9,010 | [Primary](development/42-primary.txt) · [Alternate](development/42-alternate.txt) |
| **Total** | | **720** | **202,084** | |

The two implementations shared the search over parameter ranges and
used separate routines for some of the bounds. Primary and alternate
identify the implementations, regardless of which finished first.
The logs agree on counts, recorded query digests and zero unresolved
placements. These historical calculations concern one part of the proof.
The published [minimum-five stage](../supplement/check/five/README.md)
gives the instructions for checking the current argument.

The [file index](files.tsv) records the modification times of the source
logs to the nearest earlier second. A dash marks a manifest read directly
from an archive. The log contents are unchanged. A local file time and
a checksum cannot independently establish when a result was obtained.

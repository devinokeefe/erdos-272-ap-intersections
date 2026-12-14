# Typesetting the manuscript and the two-page overview

The package contains both TeX sources and all computational inputs.
For the proof and guide only, start in the package root and run

```sh
python -I -B -S article/build.py --repeat
```

This produces Erdos272.pdf and Erdos272-overview.pdf in the package
root. Each document is compiled in two fresh directories. The option
`--repeat` requires the two results to agree byte for byte. Omitting
it builds each document once. To preserve existing, different PDF
files, use `--out` with a new directory outside the article and check
trees. The builder never replaces a different file. Auxiliary files
are created in temporary directories.

Use pdfLaTeX with the AMS classes, AMS fonts, Latin Modern, mathtools,
geometry, array, booktabs, longtable, enumitem, microtype, xcolor,
hyperref and bookmark installed. The test system used MiKTeX 25.12.
The script disables shell escape and the MiKTeX package installer.
The log check rejects unresolved citations and references, overfull
boxes, missing characters and duplicate destinations. Warning text
from MiKTeX about local package updates is independent of the
typesetting. Tool versions can affect line breaks, metadata and PDF
digests. The reproducibility test compares builds within the same
environment.

For manual compilation copy all TeX sources, preserving subdirectories,
to an empty directory. From there run pdfLaTeX three times on each of
[the manuscript](main.tex) and [the overview](overview.tex), enabling
neither shell escape nor automatic installation. No bibliography
processor, remote figure, generated table or proof transcript is
needed. Keep the original extracted sources unchanged for the
[arithmetic replay](../README.md).

The manuscript is version 1, dated 14 December 2026, by Devin O’Keefe,
Independent Researcher. The introduction describes the roles of
Codex, Claude Fable and Gemini 4 Neon and directs readers to the
[verification index](INDEX.md). The preprint is Erdos272-v1.pdf.
The builder uses the shorter output name above. See [licensing](LICENSE).

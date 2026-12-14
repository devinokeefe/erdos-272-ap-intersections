# Verification records

[Research timeline](TIMELINE.md) · [File sizes, dates and SHA-256 digests](files.tsv) · [Reproduce the calculations](../supplement/README.md)

These are selected records of the author's internal checks. The
[Zenodo supplement](https://doi.org/10.5281/zenodo.25211062) runs without
them. No saved result enters the proof.

## Which version was checked?

| Transcript | Input manifest | Environment | Stages passed |
| --- | --- | --- | ---: |
| [Windows](runs/candidate-windows.txt) | [Earlier candidate](runs/candidate-manifest.sha256), 299 files | CPython 3.12.10, Rust 1.99.0 | 13 of 13 |
| [Ubuntu under WSL](runs/candidate-linux-wsl.txt) | Same candidate | CPython 3.12.3, Rust 1.99.0 | 13 of 13 |
| [Windows, version 1](runs/v1-short-windows.txt) | [Zenodo v1](../supplement/SHA256SUMS), 302 files | CPython 3.12.10 | 2 of 13 |

Both full runs used the same computer. They agree on all 990 lines
emitted by individual stages after grouping by stage and removing elapsed
times. The order within each stage is preserved.

The manifests agree on 242 files, including the arithmetic programs,
all 92 compressed inputs, the data inventory and the proof guide. The
57 changed files comprise the manuscript and its documentation, the
supplement README and `review.py`, which checks documentation and transcripts.
Version 1 adds the [verification index](../supplement/article/INDEX.md)
and two licence notices. The earlier manifest is included to make this
comparison possible. The earlier manuscript is omitted.

The short run used a fresh extraction of the published ZIP. Its two
stages agree with the corresponding stages in both full runs. To repeat
it from the repository root with 64-bit CPython 3.12 and `lzma`, run

```sh
cd supplement
python -I -B -S verify.py --only initial common
```

For a complete calculation use the [full replay instructions](../supplement/README.md).
The `review.py --log` command expects a full transcript from the matching
manifest. Neither of the older transcripts nor the short run is a full
v1 transcript.

## Compare the records

From the repository root, run

```sh
python -I -B -S records/compare.py
```

The [comparison script](compare.py) checks all 17 indexed files, the two
manifest digests, the v1 files, the paired [development records](TIMELINE.md),
stage boundaries, certificate receipts and agreement of the recorded
outputs. The worked example reads one certificate twice.

These checks can detect a changed file or a discrepancy between runs.
They cannot authenticate the original runs, date a discovery or validate
the mathematical reductions. The [proof guide](../supplement/PROOF.md)
lists the arguments requiring mathematical review.

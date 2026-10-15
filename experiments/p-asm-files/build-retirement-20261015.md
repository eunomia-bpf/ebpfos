# P link-intermediate retirement

| Rule | Reclaimed | Check |
|---|---:|---|
| Delete pushed, unborrowed link intermediates | 16 files / 1,727,844,352 allocated bytes | All 51 final image/provider files unchanged |

[Exact paths and hashes](build-retirement-20261015.csv). One P build root remains.
WK/RT image inputs and their three current relink objects stay pinned; files
with symlink borrowers or open descriptors were excluded. No canonical input,
compressed raw evidence, source, compiler rule or admission changed. Publication
of both common-image analyses was checked against origin/main before deletion.
Compressed audit: `results/p-build-retirement-20261014/20261015-intermediates.json.gz`.

After callback publication5d5af04e9, retire 27 further owned build/scratch
paths (680,296,448 allocated bytes). Two P roots
remain; RT's corrected callback image, its aggregate relink object and pahole
executable stay pinned and SHA-unchanged. No compressed measurement raw is
deleted. Second audit: `results/p-build-retirement-20261014/20261015-callbacks.json.gz`.

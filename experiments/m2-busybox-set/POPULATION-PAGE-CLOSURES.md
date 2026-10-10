# Original accounting and assembly page-copy closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The checked private-caller headline increases **77→80/21,462 (0.3728%)**.
Two selections add **2,048 paired native/BPF cases, zero differences**.
All 42 completed selections total 71,744 pairs. These are source closures
admitted together in particular fixtures, not arbitrary caller admission.

| Selection | Complete source bodies in one admitted program | Fresh canonical stock load | Paired execution |
| --- | --- | --- | --- |
| Population accounting | `pcpu_chunk_populated`, `pcpu_chunk_depopulated`, repeated `__bitmap_set`, `__bitmap_clear` | 3,808 analyzed instructions; max/total/peak states 13/157/82; five named subprograms | 1,024 pairs; 42 reported words/case |
| Configured assembly page copy | `copy_page`, called by the compiled fixture | 19,995 instructions; states 4/195/195; two named subprograms | 1,024 pairs; 1,026 reported words/case |

Both exact objects passed a new four-vCPU KVM load on the saved canonical
`20261006-2d3e88d9f` image. Verifier limit remains 1,000,000. No verifier,
kernel or compiler change is made by this measurement step. C++ produces
code; the new Python files review recorded results only.

Population producer: `ed23fec2`. A fresh canonical extraction through the
recorded, hash-matched C++ component linker retains actual source bodies,
global definitions and initializers; selected source bitcode reproduces
byte-for-byte. Fresh read-only C++ body graphs match the producer's source
and final graphs. The source closure's four named bodies survive in the
actual admitted program, with no external implementation.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-population-page-round-20261007.tar.gz](../../results/m2-population-page-round-20261007.tar.gz), `results/m2-population-page-round-20261007`.

[Full technical record and rounds](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#population-page-closures).

# Type provenance on the pinned per-function cut (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The selected matching-image cohort has **1,031 functions, 867 compiled BPF
objects, and 167 stock-verifier admissions** in
`results/u-closure-20261004/selected-round5/coverage.tsv`. The pinned Linux
image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the linked Clang/LLVM 18.1.3 IR SHA-256 is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The running kernel is Linux 7.1.8. These are admissions, not composed
BusyBox executions.

The [TSV](type-proof-split.tsv) records every one of the **700 compiled but
unadmitted** rows, its first recorded failure, the raw first diagnostic, and
the typed-entry diagnostic where tested. The
[script](type_proof_split.py) regenerates it from
`results/v-type-proof-20261004/rejected-raw.tsv` and
`results/v-type-proof-20261004/fentry-ten/type-audit.tsv`.

| First-failure triage | Functions | Meaning |
| --- | ---: | --- |
| (a) Type provenance candidate | 72 | A scalar or unknown pointer reaches a memory access or a per-CPU pointer argument; source-level type may have been lost. |
| (b) Full type alone cannot clear the observed rejection | 53 | The diagnostic is a read-only write, range/loop/offset or pointer-operation restriction, or another typed verifier constraint. This is an observed first barrier, not a proof that no generic lowering could ever work. |
| Outside the proposed two-way type split | 575 | Import authority, BTF/ELF load, unsupported BPF form, or an interleaved diagnostic. These cannot honestly be called either lost type or intrinsically unprovable C. |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-closure-20261004/selected-round5/coverage.tsv`, `results/v-type-proof-20261004/rejected-raw.tsv`, `results/v-type-proof-20261004/fentry-ten/type-audit.tsv`, `results/v-type-proof-20261004/fentry-ten/`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-proof).

# User-memory selection and compiler retries — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 72/21,462 configured-image functions confirmed
closure-complete (0.3355%).** This review adds no admission, stock-load
failure or paired KVM case. The ledger now retains four composed compiler
attempts: two original selections and two retries. Eighteen load-control
contexts remain separate. Native objects here are unexecuted diagnostics.

V `87acca96` selects `_copy_from_user` and `check_zeroed_user` from canonical
Linux `2d3e88d9f`. The C-level graph contains two definitions, no source
globals and twelve assembly sites. MC lowering of this original module
returns **-6** before BPF generation, stock load or KVM execution. The first
unsupported site materializes the runtime user-address limit in
`check_zeroed_user`; every unsupported diagnostic is retained.

| Compiler obligation | Unsupported sites |
| --- | ---: |
| Runtime user-address limit | 2 |
| User-access state: STAC/CLAC | 5 |
| Speculation barrier | 1 |
| Faulting user load with `callbr` fixup | 2 |
| Unsigned pointer clipping | 1 |
| Copy alternative and exception fixup | 1 |

M2 rebuilds the archived C++ LLVM/libbpf extractor against saved matching
linked IR and raw BTF. Original selected `closure.bc`, `types.h` and
`source-closure.tsv` reproduce byte-for-byte. Only the replay helper's command
label changes; the source-selection arguments remain recorded unchanged.
The persistent ELF discrepancy is not used to repin the source cohort.

After the actual MC failure, the producer runs the existing generic C++
intrinsic-loop pass and native code generation as diagnostics. Original
native undefined symbols are `memset` and `rep_movs_alternative`; after
intrinsic lowering only the copy alternative remains. M2 rebuilds the
archived pass and reproduces `intrinsic-loops.bc` exactly. This transformed
module was not separately MC-lowered or stock-admitted in that attempt.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-user-memory-loops-closure-20261007.tar.gz (record)](../../archive/history/data/v-user-memory-loops-closure-20261007.tar.gz.md), `results/v-rcu-section-closure-20261007/`, `results/v-user-memory-clamp-closure-20261007/`, [results/m2-user-memory-stage-review-20261007.tar.gz (record)](../../archive/history/data/m2-user-memory-stage-review-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#user-memory-compilation).

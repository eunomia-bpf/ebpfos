# Native BTF graph recovery, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ `ebpfos-btf-types` pass now compares native import descriptions with
the matching BTF graph, rather than checking only whether a pointee exists.
Wrong pointees, lost qualifiers, incomplete records and missing pointer tags
can recover the native prototype after the actual symbol and LLVM ABI match.
Definitions retain their source prototypes. Tagged source pointers can also
seed the existing value/field analysis; unknown tags do not establish types.

The cohort repeat exposed two importer bugs. Initially empty debug records
could merge before their different members were populated. Each native record
now has a distinct LLVM debug node. Recursive callback prototypes also need a
temporary node before importing their parameters: without it, a callback could
become `void *` through a cycle. The importer now caches that temporary and
propagates unsupported graph members through already cached nodes. Callback
parameter names do not distinguish C function types. Graph comparisons share
visited pairs, preventing the exponential traversal observed in an abandoned
repeat attempt.

Both retained tests pass:

They inspect real emitted BTF for wrong pointees, qualifiers, tags, enums,
arrays, callbacks, a typedef/callback cycle, and two same-name recursive
records from separate native translation units. They also check repeated-pass
stability, byte-identical executable sections, actual ABI frames, and rejection
of an unsupported declaration-tag graph reached through a cached record.
Test Python orchestrates compilers and reads results; LLVM APIs perform fixture
IR changes. No removed Python generator was restored or invoked.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-pointees-20261005.tar.gz](../../results/v-btf-pointees-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-graph-recovery).

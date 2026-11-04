# Source record type recovery, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF analysis previously matched source records and typedefs by name
and storage size. That assigned a native type to different same-size fields
and dropped valid descriptions when several native translation units defined
the same record name. Source records and aliases now require a unique match
of their full native type graph. Typedefs cannot bypass the record comparison.
This changes descriptive analysis, not verifier provenance or authority.

The source-only regression reproduces the erroneous field description with
the recorded previous plugin. Its alias case also reproduces the bypass in
the intermediate record-only fix. All eight final cases pass: matching and
wrong layouts, direct and typedef-wrapped pointers, with one and two native
translation units. Tests inspect LLVM metadata structurally, repeat the pass,
and compare executable bytes. The existing native import, emitted-BTF,
recursive graph and argument-frame regressions also pass. Python only
orchestrates tests and reads results; no removed producer was restored or run.

This replays the same retained historical cut inputs as
[the previous measurement](BTF-GRAPH-RECOVERY.md), using its recorded objects
and decisions for comparison. Of 101 selected class (a) roots, 100 have
captured bitcode; `proc_self_get_link` remains absent. The frozen C++ planner
`dfb3b868` retargets native instrumentation before the type pass and ordinary
LLVM 18.1.3 BPF codegen. This is not a new unified pipeline census.

| Result | Recorded | Final |
| --- | ---: | ---: |
| Compiled | 100 | 100 |
| Stock-verifier accepted | 0 | 0 |
| Class (a) | 21 | 21 |
| Class (b) | 37 | 37 |
| Class (c) | 42 | 42 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-source-records-20261005.tar.gz](../../results/v-btf-source-records-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-source-records).

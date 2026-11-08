# contributor duty — differential tests of compiled closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Duty (`docs/implementation.md`, contributor row): run the compiled closures against a
separate native Linux oracle and report any mismatch with the failing input.

Passing pilots re-run through the **current** C++ passes
(`plan/x86_ir_pass.cpp`, `sections/pass.cpp`, and each pilot's linker/pass
options; no pilot option or compiler change was added). Every pilot compiles
the unchanged source bodies from canonical `2d3e88d9f`, admits them with the
stock verifier in a real KVM guest, runs a separate four-vCPU native Linux
guest on the same 1,024 logical inputs, compares every returned value, byte
and post-state, and reloads the exact object in the canonical image.

Result: **32/32 documented-passing pilots match native with zero differences;
0 mismatches to report as defects.** 1024 paired cases per pilot, 23,680
compiled/stock-admitted/running function instances, 0 external source
implementations.

First naive invocation (no per-pilot flags) reported 13 "failures"; all 13
were missing pilot flags (`needs the source linker` / `source ABI driver` /
`memory-loop pass`), one (`kfiforecords`) a stale `write-contract` build
artifact — none a differential mismatch. Correctly-flagged reruns all pass.

| pilot | functions | admitted | running | cases | diffs |
|---|---:|---:|---:|---:|---:|
| fields | 2 | 2 | 2 | 1024 | 0 |
| buffers | 2 | 2 | 2 | 1024 | 0 |
| hchacha | 2 | 2 | 2 | 1024 | 0 |
| counters | 2 | 2 | 2 | 1024 | 0 |
| refcount32 | 2 | 2 | 2 | 1024 | 0 |
| refinc | 2 | 2 | 2 | 1024 | 0 |
| minmax | 3 | 3 | 3 | 1024 | 0 |
| nullwrites | 2 | 2 | 2 | 1024 | 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/omp-sweep-`, `results/omp-sweep-refcount32-20261007`, `results/omp-v`, `results/omp-m2-pipe-limits-kvm-20261007`.

[Full technical record and rounds](../../history/2026-10-10-omp-differential-rounds.md#status).

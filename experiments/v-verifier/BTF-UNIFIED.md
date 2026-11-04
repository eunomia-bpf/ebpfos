# Unified BTF recovery and retained slot license, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The unified recipe now builds the C++ BTF pass with libbpf and runs it before
entry generation, then after indirect dispatch before private ABI packing.
The driver retains the original cut input, cleans temporary bitcode and
records recovery failures as lowering failures. These integration edits were
included in shared-checkout commit `f2e5abd4`. Python only orchestrates the
C++ passes; no removed producer was restored or invoked.

Two new pipeline regressions use the real entry pass and LLVM BPF emitter.
An import erased through LLVM APIs fails native BTF comparison before recovery
and matches it afterwards, with unchanged executable bytes and changed BTF.
An unavailable BTF input leaves the cut bitcode intact and removes partial
outputs. Nine existing orchestration tests also pass.

The same 1,031 canonical roots are attempted with compiler snapshot `f2e5abd4`
and one captured authoritative cut: 188 available source units, 843 stopped
at unavailable imports. The paired narrow scalar-slot runs differ only by
enabling type recovery. They reuse one work directory and the same frozen
native ABI dictionary, matching-image inputs and compiler binaries.

| Outcome | Control | Type recovery | Type recovery + retained license |
| --- | ---: | ---: | ---: |
| Compiled slot objects | 13 | 13 | 13 |
| Stock-verifier accepted | 5 | 5 | **6** |
| Rejected (a) | 0 | 0 | 0 |
| Rejected (b) | 1 | 1 | 4 |
| Rejected (c) | 7 | 7 | 3 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-unified-20261005.tar.gz](../../results/v-btf-unified-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-unified).

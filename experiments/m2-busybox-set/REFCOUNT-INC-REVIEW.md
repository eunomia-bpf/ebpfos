# LTO increment/decrement closure review — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**84→85/21,462 configured functions (0.3960%)** in recorded private caller
contexts. One new configured body, `refcount_inc.3570`, is admitted together
with repeated `refcount_dec_if_one` and the compiled fixture owner. This
adds one selection/1,024 pairs: **46 selections,75,840 pairs,zero differences**.
No general reference ownership, shared synchronization or subsystem admission
is inferred.

Both original bodies are extracted from the saved matching `2d3e88d9f` linked
IR. They contain the source inline assembly and have no external source callee.
Committed producer `cbced828` supplies C++ section interpretation, LLVM MC
lowering, BTF/debug parameter declarations, subprogram placement and read-only
body reporting. M2 rebuilds those tools from frozen committed C++ and headers.
Fourteen recorded producer file hashes agree. Re-extracted source, prepared
closure/native oracle, generated types and write records, final IR and BPF
object all reproduce byte-for-byte. The read-only source/final graphs and
final-module name table reproduce too. No source instruction or verifier
semantics are changed by this review.

The initial replay omitted the producer's `P_X86_TABLE` environment variable
and the MC pass refused it. That orchestration failure remains in raw output;
the successful replay supplies the same empty opcode table used by U. It is
not a new source compilation failure or a stock-verifier rejection.

The nominal four-byte `refcount_struct.refs.counter` declaration supports three
write records: increment, volatile saturation and decrement. Matching BTF/debug
layouts grant no ownership or lifetime authority. The compiled fixture owns
the actual aligned private 24-byte instance across both calls. Zero, negative,
overflow and saturation branches remain in the source; `CONFIG_BUG=n` already
removes warning output in this configured input.

Object `99322c009cb39f0d007f42d73d83eab5d4140b25a26866eb95327621b2f699f1`
passes a fresh saved-canonical four-vCPU KVM load. Stock analysis processes166
instructions at the unchanged1,000,000 limit, max/total/peak states0/13/13.
Actual FUNC records contain the driver, `refcount_inc`, and
`refcount_dec_if_one`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-refcount-inc-round-20261007.tar.gz](../../results/m2-refcount-inc-round-20261007.tar.gz), `results/m2-refcount-inc-round-20261007`.

[Full technical record and rounds](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#refcount-inc-review).

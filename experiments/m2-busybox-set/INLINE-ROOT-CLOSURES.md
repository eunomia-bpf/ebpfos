# Replayed inlined source roots — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**77/21,462 configured-image functions (0.3588%), in measured private caller
contexts.** The original `timespec64_add_safe` and `ns_to_timespec64` bodies
add two functions; their original `set_normalized_timespec64` callee repeats.
No complete subsystem, concurrent switch or two-view execution is established.

The design's verification unit includes functions inlined into its owner.
The previous evidence join required a measured root to retain a named FUNC
body. That excluded these two algorithms even though ordinary LLVM inlining
compiled them into the admitted driver. Scope names alone remain insufficient:
they cannot establish the original algorithm or exclude a probe-only fixture.

M2 freshly extracted the three bodies from the saved canonical linked IR and
reproduced U's recorded C++ compiler chain at `0e10a5b3`. Source bitcode, generated
raw-BTF declarations, six write records, source-ABI driver, final IR and final
BPF object all match the producer artifacts byte for byte. Frozen C++ sources,
headers, command arrays and comparisons are archived. `P_X86_TABLE` uses the
recorded opcode table. An initial replay omitted that required environment
variable and aborted; its log is retained. No product pass is changed.

The exact final object then passed a fresh four-vCPU KVM load on the canonical
stock image: **650 analyzed instructions**, unchanged 1,000,000 limit,
max/total/peak states **1/25/25**. Actual loaded FUNC bodies are the driver and
normalizer. The read-only C++ scope census attributes 16 non-debug instructions
to safe addition and 42 to nanosecond conversion in the verified driver. Source
and final call graphs are closed; the normalizer's two empty compiler barriers
remain in LLVM IR. Their presence grants no machine-operation exemption.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved inline-source analysis and CSV](../../archive/history/data/m2-inline-source-round-20261007.tar.gz.md), `results/m2-inline-source-round-20261007`, `results/m2-inline-source-round-20261007/u-recorded/native-kvm.log`, `results/m2-inline-source-round-20261007/u-recorded/bpf-kvm.log`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#inline-root-closures).

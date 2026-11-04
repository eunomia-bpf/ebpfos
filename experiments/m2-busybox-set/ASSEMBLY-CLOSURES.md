# Assembly bodies and static-call closure accounting

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**75/21,462 configured-image functions confirmed closure-complete (0.3495%) in checked private-fixture contexts.** This joins the two population-count bodies to the previous 73-function ledger. There are 39 distinct successful fixture selections, 68,672 paired cases and zero differences. No complete subsystem admission, concurrent switch, kernel-view execution or all-eBPF boot result is added.

P-ASM `a0f086d2` supplies `__sw_hweight32` and `__sw_hweight64` from the configured `arch/x86/lib/hweight.S` object. The original-image MC/object census reports matching instruction bytes and no special-section obligations for both extents. Their original direct caller sets are empty; the census records ten and 72 inline-assembly callers respectively. Those caller ABIs, surrounding instructions and complete contexts are separate obligations.

M2 rebuilt the recorded C++ LLVM MC lifter and component subprogram pass from that commit. With the retained driver and original assembly object, the replayed lifted IR, optimized/final IR, BPF object and lift report are byte-identical to the producer's successful selection. A read-only C++ idiom census of both lifted bodies records no detected blocking idiom, direct callee, indirect site or inline assembly. This is an explicit supplement to the original source census, not inference from the symbol name or a rewritten population-count implementation.

The exact BPF object passed a fresh four-vCPU KVM load on `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, Linux `7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026`. Function information retains the driver and both assembly bodies. The unchanged stock verifier reports:

The source ledger records both bodies in one program and one fixture selection. The driver's two function selectors are two 512-case input groups, not two separately loaded programs. Stock verification of this scalar closure does not establish any original kernel caller or concurrent execution context.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-assembly-bindings-round-20261007.tar.gz (record)](../../archive/history/data/m2-assembly-bindings-round-20261007.tar.gz.md), [results/m2-static-field-correction-20261007.tar.gz (record)](../../archive/history/data/m2-static-field-correction-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#assembly-closures).

# Full RCU barriers and ordered counters, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The compiler now lowers the full barriers used by the smaller SRCU read-side
pair. Its complete original two-body group still stops at **two GS-relative
counter increments**; it has no scheduler or hidden assembly callees.
The requested read-side pilot is not completed.

The same lowering admits the complete original `rcu_segcblist_init` and
`rcu_segcblist_add_len` group with both source exports retained as named
subprograms. **2,048 paired returns and forty-word states have zero
differences** in separate four-vCPU native and eBPF KVM guests. The exact
object also passes canonical stock admission and the unchanged source/body/
execution join. This adds two confirmed configured-source functions and
2,048 confirmed pairs: **V totals 25 accepted/running, eight traced, 44,096
paired cases**. Neither function is in the canonical BusyBox trace.
This is an ordered scalar-field and source-constructor result, not an RCU
read-side, callback execution, grace-period or reclamation result.

`tools/componentizer/idioms/hardware_fences.cpp` supplies two generic passes.
`ebpfos-hardware-fences` uses LLVM MC opcodes and operands, together with the
LLVM constraints, to recognize a full x86 `mfence` or Linux's
`lock addl $0,-4(%rsp)` scratch-stack barrier. The latter changes no bits
and returns no flags or address. Both become system-scope sequentially
consistent LLVM fences. Register outputs, unknown clobbers, extra
instructions, different accesses and nonzero adds remain original assembly.
In particular, `lfence` and `sfence` are not treated as full barriers;
`lfence`'s execution/speculation semantics are not supplied by an exchange.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-rcu-ordered-count-barriers-20261007`, `results/v-srcu-read-side-fences-20261007`, `results/v-hardware-fences-readonly-unit-20261007`, [results/v-rcu-fences-archives-20261007.json (record)](../../archive/history/data/v-rcu-fences-archives-20261007.json.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-fences).

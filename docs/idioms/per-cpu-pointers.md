# Per-CPU pointers

## Verifier-native form

A per-CPU object needs genuine per-CPU provenance, such as stock
`PTR_TO_BTF_ID | MEM_PERCPU`. An integer address or read cast cannot create
that kind. Storage type, extent and version belong to its owner.

Stock `bpf_this_cpu_ptr` and `bpf_per_cpu_ptr` describe CPU-selection
contracts. Selection returns one instance's read-only memory/BTF view;
explicit selection retains nullability and source CPU-validity conditions.
Load pointer-valued slots before using their pointees.

End-state allocations and selection are compiled owner exports. Their
representation must retain the same extent, CPU-instance and context facts.
A Linux `.ksyms` object is not an implementation of component-owned storage.
If an export cannot preserve the stock kind, the design is unresolved;
an annotation or scalar conversion cannot supply the missing provenance.

## Compiler and runtime responsibilities

LLVM MC lifts GS operands. C++ passes retain storage provenance, CPU index,
access width, NULL branches and slot loads. Selection and accesses remain
in the source context, preserving preemption/interrupt state, migration
exclusion and atomicity. Re-entry cannot switch instance halfway through
an operation.

The owner implements allocation, initialization and lifetime as compiled
exports. The compiled runtime supplies context-typed entries, epochs and
same-CPU re-entry. CPU-local machine operations without BPF meanings use
single-opcode KOperations. A code epoch alone prevents neither migration
nor unauthorized field writes.

## Soundness and limits

Select the same source CPU instance at the same execution point, with the
same width and ordering. Do not copy whole objects per call. An invalid-CPU
NULL cannot replace an operation requiring a valid CPU. Added bookkeeping
must not change a source preemption query.

Writes, atomics, explicit-index bounds, instance escape, migration across
steps and scalarized addresses need separate proofs. Read-only selection
does not grant mutable access. Stock kinds alone do not establish an
all-eBPF allocator/export implementation.

## Closure pilots

`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` are cohort candidates.
Their complete closures need controlled context inputs from compiled
exports, runs on each of four vCPUs, and a separate native oracle under
equal context. The latter reads counters, not RCU pointer lifetime.
No end-state closure proof is claimed yet.
[Status](../../experiments/v-verifier/STATUS.md).

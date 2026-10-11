# Kernel writes

The end-state rule is [checked typed pointer stores](memory-model.md). L1
checks the active function's exact source write set; the generic verifier
checks destination bounds/nullability and stored pointee type, address space
and modeled reference/RCU lifetime before granting a write. A field grant
cannot make scalar bits into a pointer or extend a scoped lifetime.

Kernel `094d11884` removes the destination-only write hook. The compiler's
named write-set rows are bound to libbpf's final `func_info` order before
`BPF_PROG_LOAD`, rather than giving all globals one union of permissions.
Fields without a checked shared non-null fact remain nullable; only a source
condition can refine a nullable destination. No compiler guard is inserted.
Fresh construction or exclusive mutation supplies no stronger fact until its
obligation is checked. **Safety-proof annotations added: 1**, the checked
current-task field obligation recorded in [memory-model.md](memory-model.md#per-cpu-helper-counterexample-and-correction-2026-10-11).

| Rule | Newly admitted in WK | Differential |
| --- | --- | --- |
| Typed stores, function-scoped authority, nullable reloads, no RCU lifetime escape | Awaiting WK; no gain attributed | Canonical two-level read and source-checked insertion each 64/64 against separate native Linux |
| Original-area CPU field writes | Scoped `bpf_preempt_disable` admits; WK increase pending | Five families, 5,120 separate-native private record matches |

[Complete matrix, messages and CSV](../../experiments/u-imports/typed-store-landing-20261010.md).
Canonical LRU/hlist/rbtree controls retain their actual failures; typed CPU
storage now uses the original area's typed root and field offsets
([control and CSVs](../../experiments/u-imports/percpu-area-effects-20261011.md));
dynamic producers and construction/publication proofs remain open. Protected
typed reads can return zero where native faults; valid-object comparisons do
not resolve that difference. [Retired destination-only controls](../history/2026-10-10-destination-only-memory-model.md).
